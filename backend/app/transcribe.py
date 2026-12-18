"""Amazon Transcribe: start a job, check on it, and turn its JSON into readable segments.

Transcribe is asynchronous: you hand it a file in S3, it works for a while (usually shorter than
the audio), and writes a JSON file back to S3. Hence start -> poll -> read.
"""
from functools import lru_cache

import boto3

from . import config, storage
from .models import Segment


@lru_cache
def client():
    return boto3.client("transcribe", region_name=config.AWS_REGION)


def job_name(job_id: str) -> str:
    return f"andaaz-{job_id}"


def start_job(job_id: str, audio_s3_key: str, media_format: str) -> None:
    bucket = config.require_bucket()
    client().start_transcription_job(
        TranscriptionJobName=job_name(job_id),
        Media={"MediaFileUri": f"s3://{bucket}/{audio_s3_key}"},
        MediaFormat=media_format,
        LanguageCode=config.TRANSCRIBE_LANGUAGE,
        OutputBucketName=bucket,
        OutputKey=storage.transcript_key(job_id),  # ending in .json => exact file name
    )


def get_status(job_id: str) -> tuple[str, str | None]:
    """Returns (status, failure_reason). status: QUEUED | IN_PROGRESS | COMPLETED | FAILED."""
    job = client().get_transcription_job(TranscriptionJobName=job_name(job_id))["TranscriptionJob"]
    return job["TranscriptionJobStatus"], job.get("FailureReason")


def parse_segments(transcribe_json: dict, pause_s: float = 0.9, max_words: int = 30) -> list[Segment]:
    """Group Transcribe's word-level items into sentence-like segments with timestamps.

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
    flush()
    return segments


def fmt_time(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def segments_to_prompt(segments: list[Segment]) -> str:
    """The text we feed the agent: one line per segment with a [mm:ss|seconds] stamp."""
    return "\n".join(f"[{fmt_time(s.start)} | {s.start:.1f}s] {s.text}" for s in segments)
