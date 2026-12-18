"""FastAPI backend.  Run:  uvicorn app.main:app --reload --port 8000

Flow (the frontend just polls GET /api/jobs/{id}):
  POST /api/jobs                save audio -> start speech-to-text          -> {job_id}
  POST /api/jobs/sample         skip audio, use the built-in sample transcript -> {job_id}
  GET  /api/jobs/{id}           status: transcribing | structuring | resolving | done | failed
  POST /api/jobs/{id}/resolve   send answers to the ambiguity questions (runs in background)
  POST /api/jobs/{id}/retry     re-run the agent after a failure (transcript is kept)
  GET  /api/jobs/{id}/audio     the recording, so the UI can replay a moment (local backend)
"""
import json
import mimetypes
import re
import threading
from pathlib import Path
from uuid import uuid4

from fastapi import BackgroundTasks, Body, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import agent, config, storage, transcribe
from .models import Recipe

app = FastAPI(title="Andaaz Se")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SAMPLE_TRANSCRIPT = Path(__file__).resolve().parent.parent / "samples" / "sample_transcript.json"
JOB_ID_RE = re.compile(r"^[0-9a-f]{12}$")

_structuring: set[str] = set()      # jobs the agent is writing a first recipe for
_resolving: set[str] = set()        # jobs the agent is updating after the user's answers
_errors: dict[str, str] = {}        # job_id -> error from the first recipe
_resolve_errors: dict[str, str] = {}
_lock = threading.Lock()


def _check_id(job_id: str) -> None:
    if not JOB_ID_RE.match(job_id):
        raise HTTPException(404, "Unknown job")


def _new_job_id() -> str:
    return uuid4().hex[:12]


@app.get("/api/health")
def health():
    return {"ok": True, "backend": config.BACKEND}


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

    job_id = _new_job_id()
    key = storage.audio_key(job_id, ext)
    storage.put_bytes(key, data, file.content_type or "application/octet-stream")  # save the audio
    transcribe.start_job(job_id, key, ext)                                         # start speech-to-text
    return {"job_id": job_id}


@app.post("/api/jobs/sample")
def create_sample_job():
    """Try the app without a recording: starts from a ready-made Hindi transcript."""
    job_id = _new_job_id()
    storage.put_json(storage.transcript_key(job_id), json.loads(SAMPLE_TRANSCRIPT.read_text(encoding="utf-8")))
    return {"job_id": job_id}


def _structure(job_id: str) -> None:
    """Background task: read the transcript, run the Strands agent, save recipe.json."""
    try:
        tj = storage.get_json(storage.transcript_key(job_id))
        if tj is None:
            raise RuntimeError("Transcript file not found")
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


def _resolve(job_id: str, answers: dict[str, str]) -> None:
    """Background task: update the recipe using the user's answers."""
    try:
        raw = storage.get_json(storage.recipe_key(job_id))
        updated = agent.resolve_ambiguities(Recipe.model_validate(raw), answers)
        storage.put_json(storage.recipe_key(job_id), updated.model_dump())
    except Exception as e:  # noqa: BLE001
        _resolve_errors[job_id] = f"{type(e).__name__}: {e}"
    finally:
        with _lock:
            _resolving.discard(job_id)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str, background: BackgroundTasks):
    _check_id(job_id)

    if job_id in _resolving:
        return {"status": "resolving"}

    recipe = storage.get_json(storage.recipe_key(job_id))
    if recipe is not None:
        tj = storage.get_json(storage.transcript_key(job_id))
        segs = [s.model_dump() for s in transcribe.parse_segments(tj)] if tj else []
        return {
            "status": "done",
            "recipe": recipe,
            "transcript": segs,
            "has_audio": storage.find_audio(job_id) is not None,
            "resolve_error": _resolve_errors.pop(job_id, None),
        }

    if job_id in _errors:
        return {"status": "failed", "error": _errors[job_id]}
    if job_id in _structuring:
        return {"status": "structuring"}

    if storage.get_json(storage.transcript_key(job_id)) is None:
        try:
            status, reason = transcribe.get_status(job_id)
        except transcribe.UnknownJob:
            raise HTTPException(404, "Unknown job")
        if status == "FAILED":
            return {"status": "failed", "error": reason or "Transcription failed"}
        return {"status": "transcribing"}

    with _lock:
        if job_id not in _structuring:
            _structuring.add(job_id)
            background.add_task(_structure, job_id)
    return {"status": "structuring"}


@app.post("/api/jobs/{job_id}/retry")
def retry(job_id: str, background: BackgroundTasks):
    _check_id(job_id)
    if storage.get_json(storage.transcript_key(job_id)) is None:
        raise HTTPException(409, "Nothing to retry yet")
    _errors.pop(job_id, None)
    with _lock:
        if job_id not in _structuring:
            _structuring.add(job_id)
            background.add_task(_structure, job_id)
    return {"status": "structuring"}


@app.post("/api/jobs/{job_id}/resolve")
def resolve(job_id: str, background: BackgroundTasks, answers: dict[str, str] = Body(...)):
    _check_id(job_id)
    raw = storage.get_json(storage.recipe_key(job_id))
    if raw is None:
        raise HTTPException(409, "Recipe isn't ready yet")
    valid = {a["id"] for a in raw.get("ambiguities", [])}
    answers = {k: v.strip() for k, v in answers.items() if k in valid and v.strip()}
    if not answers:
        raise HTTPException(400, "Answer at least one question")
    _resolve_errors.pop(job_id, None)
    with _lock:
        if job_id in _resolving:
            return {"status": "resolving"}
        _resolving.add(job_id)
    background.add_task(_resolve, job_id, answers)
    return {"status": "resolving"}


@app.get("/api/jobs/{job_id}/audio")
def audio(job_id: str):
    _check_id(job_id)
    path = storage.find_audio(job_id)
    if path is None:
        raise HTTPException(404, "No audio for this job")
    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type)


# ---- serve the built frontend (after `npm run build` in frontend/) so one command runs everything ----
DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if DIST.exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=DIST, html=True), name="web")
