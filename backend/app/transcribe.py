"""Speech-to-text. Two engines behind the same three functions:

  local -> faster-whisper running on your CPU (offline after the first model download)
  aws   -> Amazon Transcribe (async job: start -> poll -> read result from S3)

Both produce the same Transcribe-style JSON (word items with start_time/end_time), so everything
after this file (segments, agent, API) doesn't care which engine ran.
"""
import threading
from functools import lru_cache

from . import config, storage
from .models import Segment


class UnknownJob(Exception):
    pass


def job_name(job_id: str) -> str:
    return f"andaaz-{job_id}"


# =====================================================================
# local engine: faster-whisper
# =====================================================================
_local_status: dict[str, tuple[str, str | None]] = {}
_whisper_lock = threading.Semaphore(1)  # one transcription at a time: CPU is the bottleneck


@lru_cache
def _whisper_model():
    from faster_whisper import WhisperModel

    # int8 on CPU: ~4x less memory and much faster than float32, tiny quality loss
    return WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")


def _run_whisper(audio_path: str) -> list[tuple[str, float, float]]:
    """Returns [(word, start_sec, end_sec), ...]. Separate function so tests can fake it."""
    lang = config.TRANSCRIBE_LANGUAGE.split("-")[0]
    segments, _info = _whisper_model().transcribe(
        audio_path, language=lang, word_timestamps=True, vad_filter=True, beam_size=5
    )
    words = []
    for seg in segments:
        for w in seg.words or []:
            words.append((w.word.strip(), float(w.start), float(w.end)))
    return words


def words_to_transcribe_json(words: list[tuple[str, float, float]]) -> dict:
    """Wrap word timings in the same JSON shape Amazon Transcribe produces."""
    items = [
        {
            "type": "pronunciation",
            "start_time": f"{s:.3f}",
            "end_time": f"{e:.3f}",
            "alternatives": [{"confidence": "1.0", "content": w}],
        }
        for w, s, e in words
        if w
    ]
    text = " ".join(w for w, _, _ in words if w)
    return {"status": "COMPLETED", "results": {"transcripts": [{"transcript": text}], "items": items}}


def _local_worker(job_id: str, audio_key: str) -> None:
    try:
        with _whisper_lock:
            words = _run_whisper(str(storage.local_path(audio_key)))
        storage.put_json(storage.transcript_key(job_id), words_to_transcribe_json(words))
        _local_status[job_id] = ("COMPLETED", None)
    except Exception as e:  # noqa: BLE001
        _local_status[job_id] = ("FAILED", f"{type(e).__name__}: {e}")


# =====================================================================
# aws engine: Amazon Transcribe
# =====================================================================
@lru_cache
def _aws_client():
    import boto3

    return boto3.client("transcribe", region_name=config.AWS_REGION)


# =====================================================================
# public API
# =====================================================================
def start_job(job_id: str, audio_s3_key: str, media_format: str) -> None:
    if config.IS_LOCAL:
        _local_status[job_id] = ("IN_PROGRESS", None)
        threading.Thread(target=_local_worker, args=(job_id, audio_s3_key), daemon=True).start()
        return
    bucket = config.require_bucket()
    _aws_client().start_transcription_job(
        TranscriptionJobName=job_name(job_id),
        Media={"MediaFileUri": f"s3://{bucket}/{audio_s3_key}"},
        MediaFormat=media_format,
        LanguageCode=config.TRANSCRIBE_LANGUAGE,
        OutputBucketName=bucket,
        OutputKey=storage.transcript_key(job_id),  # ending in .json => exact file name
    )


def get_status(job_id: str) -> tuple[str, str | None]:
    """Returns (status, failure_reason). status: IN_PROGRESS | COMPLETED | FAILED."""
    if config.IS_LOCAL:
        if job_id in _local_status:
            return _local_status[job_id]
        if storage.get_json(storage.transcript_key(job_id)) is not None:  # e.g. server restarted
            return "COMPLETED", None
        raise UnknownJob(job_id)
    from botocore.exceptions import ClientError

    try:
        job = _aws_client().get_transcription_job(TranscriptionJobName=job_name(job_id))["TranscriptionJob"]
    except ClientError as e:
        raise UnknownJob(job_id) from e
    return job["TranscriptionJobStatus"], job.get("FailureReason")


# =====================================================================
# engine-independent: JSON -> readable segments
# =====================================================================
def parse_segments(transcribe_json: dict, pause_s: float = 0.9, max_words: int = 30) -> list[Segment]:
    """Group word-level items into sentence-like segments with timestamps.

    A new segment starts when: there's a pause longer than `pause_s`, the previous item was
    sentence punctuation, or the segment hit `max_words`.
    """
    items = transcribe_json["results"]["items"]
    segments: list[Segment] = []
    words: list[str] = []
    seg_start = seg_end = 0.0
    last_end = None

    def flush():
        nonlocal words
        if words:
            segments.append(Segment(start=seg_start, end=seg_end, text=" ".join(words)))
            words = []

    for it in items:
        content = it["alternatives"][0]["content"]
        if it["type"] == "punctuation":
            if words:
                words[-1] += content
                if content in ".?!।":
                    flush()
            continue
        start, end = float(it["start_time"]), float(it["end_time"])
        if words and last_end is not None and (start - last_end > pause_s or len(words) >= max_words):
            flush()
        if not words:
            seg_start = start
        words.append(content)
        seg_end = end
        last_end = end
        if content and content[-1] in ".?!।":  # Whisper attaches punctuation to the word
            flush()
    flush()
    return segments


def fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def segments_to_prompt(segments: list[Segment]) -> str:
    """The text we feed the agent: one line per segment with a [mm:ss | seconds] stamp."""
    return "\n".join(f"[{fmt_time(s.start)} | {s.start:.1f}s] {s.text}" for s in segments)
