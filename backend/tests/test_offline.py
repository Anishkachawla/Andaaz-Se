"""Tests that need no AWS. Run from backend/:  pytest -q"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app import main, transcribe  # noqa: E402
from app.models import AmbiguityFlag, Ingredient, Recipe, Step  # noqa: E402

SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "sample_transcript.json"


def load_segments():
    return transcribe.parse_segments(json.loads(SAMPLE.read_text(encoding="utf-8")))


def test_segments_are_sentences_with_increasing_times():
    segs = load_segments()
    assert len(segs) == 11                       # one per sentence in the sample
    assert all(s.end > s.start for s in segs)
    assert [s.start for s in segs] == sorted(s.start for s in segs)
    assert segs[1].text.startswith("अब कढ़ाई में थोड़ा सा घी")
    assert segs[1].text.endswith(".")


def test_prompt_has_timestamps():
    prompt = transcribe.segments_to_prompt(load_segments())
    first = prompt.splitlines()[0]
    assert first.startswith("[00:02 | 2.0s]")
    assert len(prompt.splitlines()) == 11


def test_pause_splits_segments():
    raw = {"results": {"items": [
        {"type": "pronunciation", "start_time": "0.0", "end_time": "0.5", "alternatives": [{"content": "a"}]},
        {"type": "pronunciation", "start_time": "3.0", "end_time": "3.5", "alternatives": [{"content": "b"}]},
    ]}}
    assert [s.text for s in transcribe.parse_segments(raw)] == ["a", "b"]


def test_recipe_schema_roundtrip():
    r = Recipe(
        title="Gajar ka halwa", summary="x",
        ingredients=[Ingredient(name="milk", quantity_is_vague=True, heard_phrase="इतना सा")],
        steps=[Step(order=1, instruction="Add milk", sensory_cue="carrots darker")],
        ambiguities=[AmbiguityFlag(id="a1", heard_phrase="इतना सा", about="milk", question="How much?")],
    )
    assert Recipe.model_validate(json.loads(r.model_dump_json())) == r


def test_api_rejects_bad_requests():
    c = TestClient(main.app)
    assert c.get("/api/health").json()["ok"] is True
    assert c.get("/api/jobs/../../etc").status_code in (404, 405)
    assert c.get("/api/jobs/NOTVALID").status_code == 404
    r = c.post("/api/jobs", files={"file": ("x.exe", b"123")})
    assert r.status_code == 400
    r = c.post("/api/jobs", files={"file": ("x.mp3", b"")})
    assert r.status_code == 400
