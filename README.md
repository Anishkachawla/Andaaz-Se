# Andaaz Se

Turn your dadi's running cooking commentary into a recipe a first-timer can follow, and keep the
cues that matter ("when the carrots turn a deeper colour, add the milk").

Built for **Winter Hacks** (WeMakeDevs x AWS Builder Center) with **Strands Agents**, AWS's open-source
agent SDK, running fully on your own machine with open models (Whisper + Ollama).

## The hard part: "thoda sa" comes with a gesture the microphone can't capture
We don't guess. Every vague or gestural amount becomes an **ambiguity flag** with the timestamp,
her exact words, a plain question and concrete options. The cook answers, the agent rewrites the
recipe with the real quantities. Nothing is invented.

## How it works
1. Upload a recording
2. **faster-whisper** transcribes the Hindi with word-level timestamps (on-device, private)
3. A **Strands agent** (model served by Ollama) returns a typed `Recipe`: ingredients, steps, sensory cues, ambiguity flags
4. User answers the flagged questions -> agent produces the final recipe

Where AWS fits: **Strands Agents** (AWS open source) is the agent framework. The same agent code can run on
Amazon Bedrock by setting `BACKEND=aws` (S3 + Transcribe + Bedrock are wired in as an alternative backend).

## Run it
See [docs/SETUP.md](docs/SETUP.md).

## Layout
```
backend/app/       config, models (schema), storage, transcribe (Whisper|Transcribe), agent (Strands), main (FastAPI)
backend/scripts/   01_check_setup, 02_transcribe_cli, 03_recipe_from_transcript
backend/samples/   sample Hindi transcript for testing without audio
backend/tests/     offline tests (incl. full API flow with the models faked)
frontend/          React + Vite + Tailwind: animated landing page, recorder, progress, recipe and questions
docs/              SETUP.md (run it), SUBMISSION.md (demo video script, writeup, checklist)
```
