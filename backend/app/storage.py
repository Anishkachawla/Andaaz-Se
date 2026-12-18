"""Thin wrapper around S3. We use S3 as our whole 'database':

  jobs/<job_id>/audio.<ext>        the uploaded recording
  jobs/<job_id>/transcript.json    Transcribe's output
  jobs/<job_id>/recipe.json        the structured recipe from the Strands agent
"""
import json
from functools import lru_cache
from typing import Optional

import boto3
from botocore.exceptions import ClientError

from . import config


@lru_cache
def s3():
    return boto3.client("s3", region_name=config.AWS_REGION)


def audio_key(job_id: str, ext: str) -> str:
    return f"jobs/{job_id}/audio.{ext}"


def transcript_key(job_id: str) -> str:
    return f"jobs/{job_id}/transcript.json"


def recipe_key(job_id: str) -> str:
    return f"jobs/{job_id}/recipe.json"


def put_bytes(key: str, data: bytes, content_type: str = "application/octet-stream") -> None:
    s3().put_object(Bucket=config.require_bucket(), Key=key, Body=data, ContentType=content_type)


def put_json(key: str, obj: dict) -> None:
    put_bytes(key, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")


def get_json(key: str) -> Optional[dict]:
    """Return parsed JSON, or None if the object doesn't exist yet."""
    try:
        resp = s3().get_object(Bucket=config.require_bucket(), Key=key)
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return None
        raise
    return json.loads(resp["Body"].read())
