"""Step 2: audio file -> speech-to-text (Whisper locally, or Transcribe on AWS) -> timestamped transcript.
Run from backend/:  python scripts/02_transcribe_cli.py path/to/clip.mp3
Saves out/transcript.json so step 3 can reuse it without re-transcribing.
Local mode: the first run downloads the Whisper model (~460 MB for "small"), so it needs internet once.
"""
import json
import sys
import time
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import storage, transcribe  # noqa: E402


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python scripts/02_transcribe_cli.py <audio file>")
    path = Path(sys.argv[1])
    ext = path.suffix.lstrip(".").lower()
    job_id = uuid4().hex[:12]

    print(f"Saving {path.name} ...")
    key = storage.audio_key(job_id, ext)
    storage.put_bytes(key, path.read_bytes())

    print("Transcribing (on CPU this can take a few minutes for longer clips) ...")
    transcribe.start_job(job_id, key, ext)

    while True:
        status, reason = transcribe.get_status(job_id)
        print(f"  status: {status}")
        if status == "COMPLETED":
            break
        if status == "FAILED":
            sys.exit(f"Transcription failed: {reason}")
        time.sleep(3)

    raw = storage.get_json(storage.transcript_key(job_id))
    out = Path("out")
    out.mkdir(exist_ok=True)
    (out / "transcript.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n--- transcript ---")
    print(transcribe.segments_to_prompt(transcribe.parse_segments(raw)))
    print("\nSaved out/transcript.json")


if __name__ == "__main__":
    main()
