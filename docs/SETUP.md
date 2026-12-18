# Andaaz Se: setup, step by step (local, no AWS account)

Goal: get from zero to "audio file in, recipe out" on your laptop. Each step says **what** and **why**.

```
 recording (mp3/mp4/m4a)
        |
        v
 [ faster-whisper ]  speech-to-text on your CPU, Hindi, word timestamps
        |
        v
 [ Strands Agent  +  Ollama model ]  -> Recipe JSON (steps, sensory cues, AMBIGUITY FLAGS)
        |
        v
 FastAPI  <---->  React UI (next phase)         files are saved in backend/data/
```

- **Strands Agents**: AWS's open-source SDK for building AI agents (this is the "built on AWS" part, and it needs no AWS account). An agent is a model plus a system prompt.
- **Ollama**: a free app that runs open-source LLMs on your machine. Strands talks to it.
- **faster-whisper**: OpenAI's Whisper speech model, optimised for CPUs.
- **Pydantic `Recipe` schema** (`app/models.py`): the model is forced to answer in this exact shape.

---

## 0. Install the basics
Python 3.10+ (`python --version`), Git, VS Code.

## 1. Fresh GitHub repo (do this first)
The hackathon checks commit history against the event dates, so the repo must start now.
```bash
cd andaaz-se
git init
git add .
git commit -m "Initial scaffold"
# create an EMPTY public repo named andaaz-se on github.com, then:
git remote add origin https://github.com/<you>/andaaz-se.git
git branch -M main
git push -u origin main
```
Commit often with real messages.

## 2. Install Ollama and pull a model
1. Download from <https://ollama.com> and install. It runs in the background.
2. Pull a model (about 5 GB, one time):
   ```bash
   ollama pull llama3.1:8b
   ```
   It supports Hindi and tool calling. If Hindi output is weak, try `ollama pull qwen3:8b` and set `OLLAMA_MODEL=qwen3:8b` in `.env`.
3. Check: `ollama list` shows the model.

16 GB RAM is enough for an 8B model, but close other heavy apps. With no GPU it runs on the CPU, so expect a few minutes per recipe. That's normal.

## 3. Python environment
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```
`.env` already defaults to `BACKEND=local`. Nothing to edit unless you change models.

## 4. Smoke tests, in order
```bash
pytest -q                                      # offline tests, no models. Should say 9 passed.
python scripts/01_check_setup.py               # Whisper installed, Ollama running, model replies
python scripts/03_recipe_from_transcript.py    # agent on the built-in sample transcript (no audio needed)
python scripts/02_transcribe_cli.py my_clip.mp3            # your own audio -> transcript (downloads Whisper model once, needs internet)
python scripts/03_recipe_from_transcript.py out/transcript.json
```
Record `my_clip.mp3` on your phone: 30-90 seconds of someone narrating a recipe in Hindi/Hinglish, using phrases like "thoda sa", "andaaz se", "itna sa", and cues like "jab rang gehra ho jaye". Keep it short at first, since CPU time scales with length.

## 5. Run the whole app
You need Node 18+ (`node --version`) for the frontend.

**Everyday development (two terminals)**
```bash
# terminal 1, in backend/ with the venv active
uvicorn app.main:app --reload --port 8000

# terminal 2
cd frontend
npm install        # first time only
npm run dev        # open http://localhost:5173
```
The dev server forwards `/api` calls to the backend on port 8000.

**One server, for the demo video**
```bash
cd frontend && npm run build      # creates frontend/dist
cd ../backend && uvicorn app.main:app --port 8000   # open http://localhost:8000
```
The backend serves the built frontend itself.

**Work on the UI without waiting for the slow models**
```bash
cd backend && python scripts/fake_server.py
```
This runs the real API with canned Whisper and LLM results (a few seconds of fake progress), so you can test upload, progress, recipe and answering the flags instantly. Never use it for the real demo.

Microphone recording only works on `localhost` or https, which is fine for this setup. The API docs are at <http://localhost:8000/docs>.

**Page map**
- `#/` landing page
- `#/studio` record or upload
- `#/studio/<id>` a job. Refreshing the page resumes it.
- `#/sample` a ready-made sample recipe that works even without the backend

---

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| `Connection refused` on port 11434 | Ollama isn't running. Open the Ollama app or run `ollama serve` |
| `model 'llama3.1:8b' not found` | run `ollama pull llama3.1:8b` |
| "Model failed to return a valid recipe" | small models sometimes break the JSON. The code retries 3 times. Try `qwen3:8b`, or a shorter clip |
| Transcription very slow | set `WHISPER_MODEL=base` for dev (faster, less accurate). Use `small` for the final demo |
| Hindi words come out wrong | try `WHISPER_MODEL=medium` for the demo clip (slower), and record close to the mic |
| Mic button says access is blocked | click the lock icon in the address bar and allow the microphone, or upload a file |
| Page says it can't reach the server | the backend isn't running on port 8000 |
| Out of memory | close browsers/IDEs, or use `OLLAMA_MODEL=llama3.2:3b` (lower quality) |

## Optional appendix: AWS version
Set `BACKEND=aws` in `.env` plus `S3_BUCKET`, `AWS_REGION` (and `aws configure`) to use S3 + Amazon Transcribe + Bedrock instead. Not needed for the hackathon, and it can cost money if misused, so skip it unless you want it.
