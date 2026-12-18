"""Run the API with FAKE models, for building/demoing the frontend without waiting on the CPU.
Run from backend/:  python scripts/fake_server.py      (then `npm run dev` in frontend/)

Whisper and the LLM are replaced by canned results (with short delays so you can see the progress
screens). Everything else (storage, endpoints, polling) is the real code.
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import uvicorn  # noqa: E402

from app import agent, config, transcribe  # noqa: E402
from app.models import Recipe  # noqa: E402

config.DATA_DIR = ROOT / "data_fake"
SAMPLE_T = json.loads((ROOT / "samples" / "sample_transcript.json").read_text(encoding="utf-8"))
SAMPLE_R = json.loads((ROOT / "samples" / "sample_recipe.json").read_text(encoding="utf-8"))
WORDS = [(i["alternatives"][0]["content"], float(i["start_time"]), float(i["end_time"]))
         for i in SAMPLE_T["results"]["items"] if i["type"] == "pronunciation"]


def fake_whisper(path):
    time.sleep(4)
    return WORDS


def fake_extract(segments):
    time.sleep(4)
    return Recipe.model_validate(SAMPLE_R)


def fake_resolve(recipe, answers):
    time.sleep(3)
    out = recipe.model_copy(deep=True)
    for flag in out.ambiguities:
        if flag.id in answers:
            flag.resolved_answer = answers[flag.id]
            for ing in out.ingredients:
                if ing.heard_phrase == flag.heard_phrase:
                    ing.quantity, ing.quantity_is_vague = answers[flag.id], False
    return out


transcribe._run_whisper = fake_whisper
agent.extract_recipe = fake_extract
agent.resolve_ambiguities = fake_resolve

if __name__ == "__main__":
    print("FAKE models: canned transcript + recipe. Real models are not used.")
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
