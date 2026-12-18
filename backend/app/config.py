"""Central config. Everything comes from environment variables (.env file locally)."""
import os

from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET", "")
TRANSCRIBE_LANGUAGE = os.getenv("TRANSCRIBE_LANGUAGE", "hi-IN")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID") or None  # None -> Strands default

# Formats Amazon Transcribe accepts (video files like .mp4 work too: it reads the audio track)
ALLOWED_FORMATS = {"mp3", "mp4", "wav", "m4a", "webm", "ogg", "flac", "amr"}
MAX_UPLOAD_MB = 50


def require_bucket() -> str:
    if not S3_BUCKET:
        raise RuntimeError("S3_BUCKET is not set. Copy .env.example to .env and fill it in.")
    return S3_BUCKET
