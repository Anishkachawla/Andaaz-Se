"""FastAPI backend.  Run:  uvicorn app.main:app --reload --port 8000

Flow:
  POST /api/jobs            upload audio -> S3 -> start Transcribe        -> {job_id}
  GET  /api/jobs/{id}       poll. transcribing -> structuring -> done(+recipe)
  POST /api/jobs/{id}/resolve   send answers to ambiguity questions -> updated recipe
"""
import re
import threading

from botocore.exceptions import ClientError
from fastapi import BackgroundTasks, Body, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from uuid import uuid4

from . import agent, config, storage, transcribe
from .models import Recipe

app = FastAPI(title="Andaaz Se")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

JOB_ID_RE = re.compile(r"^[0-9a-f]{12}$")
_structuring: set[str] = set()      # jobs the agent is working on right now
_errors: dict[str, str] = {}        # job_id -> error message
_lock = threading.Lock()


def _check_id(job_id: str) -> None:
    if not JOB_ID_RE.match(job_id):
        raise HTTPException(404, "Unknown job")


@app.get("/api/health")
def health():
    return {"ok": True, "bucket_configured": bool(config.S3_BUCKET), "region": config.AWS_REGION}


@app.post("/api/jobs")
def create_job(file: UploadFile = File(...)):
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in config.ALLOWED_FORMATS:
        raise HTTPException(400, f"Unsupported file type '.{ext}'. Use one of: {sorted(config.ALLOWED_FORMATS)}")
    data = file.file.read(config.MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File too big (max {config.MAX_UPLOAD_MB} MB)")
    if not data:
        raise HTTPException(400, "Empty file")

    job_id = uuid4().hex[:12]
    key = storage.audio_key(job_id, ext)
    storage.put_bytes(key, data, file.content_type or "application/octet-stream")  # -> S3
    transcribe.start_job(job_id, key, ext)                                         # -> Transcribe
    return {"job_id": job_id}


def _structure(job_id: str) -> None:
    """Background task: read transcript from S3, run the Strands agent, save recipe.json."""
    try:
        tj = storage.get_json(storage.transcript_key(job_id))
        if tj is None:
            raise RuntimeError("Transcript file not found in S3")
        segments = transcribe.parse_segments(tj)
        if not segments:
            raise RuntimeError("No speech detected in the recording")
        recipe = agent.extract_recipe(segments)
        storage.put_json(storage.recipe_key(job_id), recipe.model_dump())
    except Exception as e:  # noqa: BLE001 - surface any failure to the UI
        _errors[job_id] = f"{type(e).__name__}: {e}"
    finally:
        with _lock:
            _structuring.discard(job_id)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, background: BackgroundTasks):
    _check_id(job_id)

    recipe = storage.get_json(storage.recipe_key(job_id))
    if recipe is not None:
        tj = storage.get_json(storage.transcript_key(job_id))
        segs = [s.model_dump() for s in transcribe.parse_segments(tj)] if tj else []
        return {"status": "done", "recipe": recipe, "transcript": segs}

    if job_id in _errors:
        return {"status": "failed", "error": _errors[job_id]}
    if job_id in _structuring:
        return {"status": "structuring"}

    try:
        status, reason = transcribe.get_status(job_id)
    except ClientError:
        raise HTTPException(404, "Unknown job")
    if status == "FAILED":
        return {"status": "failed", "error": reason or "Transcription failed"}
    if status != "COMPLETED":
        return {"status": "transcribing"}

    with _lock:
        if job_id not in _structuring:
            _structuring.add(job_id)
            background.add_task(_structure, job_id)
    return {"status": "structuring"}


@app.post("/api/jobs/{job_id}/resolve")
def resolve(job_id: str, answers: dict[str, str] = Body(...)):
    _check_id(job_id)
    raw = storage.get_json(storage.recipe_key(job_id))
    if raw is None:
        raise HTTPException(409, "Recipe isn't ready yet")
    try:
        updated = agent.resolve_ambiguities(Recipe.model_validate(raw), answers)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"{type(e).__name__}: {e}")
    storage.put_json(storage.recipe_key(job_id), updated.model_dump())
    return {"recipe": updated.model_dump()}
