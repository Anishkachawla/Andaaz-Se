"""Where files live. Same functions, two places:

  local  -> folder on disk (DATA_DIR, default backend/data/)
  aws    -> S3 bucket

Layout (same keys either way):
  jobs/<job_id>/audio.<ext>        the uploaded recording
  jobs/<job_id>/transcript.json    transcript (Transcribe-style JSON with word timestamps)
  jobs/<job_id>/recipe.json        the structured recipe from the Strands agent
"""
import json
from functools import lru_cache
from pathlib import Path
from typing import Optional

from . import config


def audio_key(job_id: str, ext: str) -> str:
    return f"jobs/{job_id}/audio.{ext}"


def transcript_key(job_id: str) -> str:
    return f"jobs/{job_id}/transcript.json"


def recipe_key(job_id: str) -> str:
    return f"jobs/{job_id}/recipe.json"


# ---------- local ----------
def local_path(key: str) -> Path:
    p = (config.DATA_DIR / key).resolve()
    if config.DATA_DIR.resolve() not in p.parents:  # never escape the data folder
        raise ValueError("bad key")
    return p


def find_audio(job_id: str) -> Optional[Path]:
    """Path of the saved recording (local backend only; None on AWS or if absent)."""
    if not config.IS_LOCAL:
        return None
    folder = local_path(f"jobs/{job_id}/x").parent
    return next(iter(sorted(folder.glob("audio.*"))), None) if folder.exists() else None


# ---------- aws ----------
@lru_cache
def s3():
    import boto3  # imported lazily so local mode never touches AWS code

    return boto3.client("s3", region_name=config.AWS_REGION)


# ---------- public API ----------
def put_bytes(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    if config.IS_LOCAL:
        p = local_path(key)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    else:
        s3().put_object(Bucket=config.require_bucket(), Key=key, Body=data, ContentType=content_type)


def put_json(key: str, obj: dict) -> None:
    put_bytes(key, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")


def get_json(key: str) -> Optional[dict]:
    """Return parsed JSON, or None if it doesn't exist yet."""
    if config.IS_LOCAL:
        p = local_path(key)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    from botocore.exceptions import ClientError

    try:
        resp = s3().get_object(Bucket=config.require_bucket(), Key=key)
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return None
        raise
    return json.loads(resp["Body"].read())
