"""Central config. Everything comes from environment variables (.env file locally).

BACKEND=local (default): faster-whisper + Ollama (via Strands) + files on disk. No AWS account.
BACKEND=aws:            S3 + Amazon Transcribe + Amazon Bedrock (via Strands). Needs an AWS account.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BACKEND = os.getenv("BACKEND", "local").lower()
IS_LOCAL = BACKEND == "local"

# --- local backend ---
DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")  # tiny/base/small/medium (bigger = better Hindi, slower)
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")

# --- aws backend ---
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
S3_BUCKET = os.getenv("S3_BUCKET", "")
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID") or None  # None -> Strands default

# --- shared ---
TRANSCRIBE_LANGUAGE = os.getenv("TRANSCRIBE_LANGUAGE", "hi-IN")  # Whisper uses the part before '-'
ALLOWED_FORMATS = {"mp3", "mp4", "wav", "m4a", "webm", "ogg", "flac", "amr"}
MAX_UPLOAD_MB = 50


def require_bucket() -> str:
    if not S3_BUCKET:
        raise RuntimeError("S3_BUCKET is not set (only needed when BACKEND=aws).")
    return S3_BUCKET
