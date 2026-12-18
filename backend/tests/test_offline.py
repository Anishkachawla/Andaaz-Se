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


# ---------- local-backend end-to-end, with the heavy parts (Whisper, LLM) faked ----------
import time  # noqa: E402

import pytest  # noqa: E402

from app import agent, config, storage  # noqa: E402


@pytest.fixture
def local_env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BACKEND", "local")
    monkeypatch.setattr(config, "IS_LOCAL", True)
    monkeypatch.setattr(config, "DATA_DIR", tmp_path / "data")
    transcribe._local_status.clear()
    main._errors.clear()
    main._structuring.clear()

    raw = json.loads(SAMPLE.read_text(encoding="utf-8"))
    fake_words = [(i["alternatives"][0]["content"], float(i["start_time"]), float(i["end_time"]))
                  for i in raw["results"]["items"] if i["type"] == "pronunciation"]
    monkeypatch.setattr(transcribe, "_run_whisper", lambda path: fake_words)

    fake_recipe = Recipe(
        title="Gajar ka halwa", summary="x",
        ingredients=[Ingredient(name="milk", quantity_is_vague=True, heard_phrase="इतना सा", timestamp=44.0)],
        steps=[Step(order=1, instruction="Add milk")],
        ambiguities=[AmbiguityFlag(id="a1", heard_phrase="इतना सा", about="milk", question="How much?")],
    )
    monkeypatch.setattr(agent, "extract_recipe", lambda segs: fake_recipe)

    def fake_resolve(recipe, answers):
        out = recipe.model_copy(deep=True)
        out.ambiguities[0].resolved_answer = answers["a1"]
        return out

    monkeypatch.setattr(agent, "resolve_ambiguities", fake_resolve)


def poll(c, job_id, want, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        body = c.get(f"/api/jobs/{job_id}").json()
        if body["status"] == want:
            return body
        assert body["status"] != "failed", body
        time.sleep(0.05)
    raise AssertionError(f"never reached {want}")


def test_local_end_to_end(local_env):
    c = TestClient(main.app)
    r = c.post("/api/jobs", files={"file": ("halwa.mp3", b"fake-audio-bytes")})
    assert r.status_code == 200
    job_id = r.json()["job_id"]
    assert storage.local_path(storage.audio_key(job_id, "mp3")).exists()

    done = poll(c, job_id, "done")
    assert done["recipe"]["ambiguities"][0]["id"] == "a1"
    assert len(done["transcript"]) == 11
    assert storage.local_path(storage.recipe_key(job_id)).exists()

    assert done["has_audio"] is True
    assert c.get(f"/api/jobs/{job_id}/audio").content == b"fake-audio-bytes"

    assert c.post(f"/api/jobs/{job_id}/resolve", json={"zzz": "x"}).status_code == 400   # unknown flag id
    assert c.post(f"/api/jobs/{job_id}/resolve", json={"a1": "1 cup"}).json()["status"] == "resolving"
    final = poll(c, job_id, "done")
    assert final["recipe"]["ambiguities"][0]["resolved_answer"] == "1 cup"


def test_unknown_job_is_404(local_env):
    assert TestClient(main.app).get("/api/jobs/aaaaaaaaaaaa").status_code == 404


def test_local_storage_blocks_path_escape(local_env):
    with pytest.raises(ValueError):
        storage.local_path("../../etc/passwd")


def test_whisper_words_roundtrip_through_parser():
    words = [("नमस्ते.", 0.0, 0.5), ("गाजर", 3.0, 3.4), ("लो।", 3.5, 3.8)]
    segs = transcribe.parse_segments(transcribe.words_to_transcribe_json(words))
    assert [s.text for s in segs] == ["नमस्ते.", "गाजर लो।"]
    assert segs[1].start == 3.0


def test_sample_job_skips_audio(local_env):
    c = TestClient(main.app)
    job_id = c.post("/api/jobs/sample").json()["job_id"]
    done = poll(c, job_id, "done")
    assert done["has_audio"] is False
    assert c.get(f"/api/jobs/{job_id}/audio").status_code == 404


def test_agent_failure_then_retry(local_env, monkeypatch):
    c = TestClient(main.app)
    good = agent.extract_recipe

    def boom(segs):
        raise RuntimeError("model returned junk")

    monkeypatch.setattr(agent, "extract_recipe", boom)
    job_id = c.post("/api/jobs/sample").json()["job_id"]
    c.get(f"/api/jobs/{job_id}")                       # kicks off the (failing) agent
    failed = c.get(f"/api/jobs/{job_id}").json()
    assert failed["status"] == "failed" and "junk" in failed["error"]

    monkeypatch.setattr(agent, "extract_recipe", good)
    assert c.post(f"/api/jobs/{job_id}/retry").json()["status"] == "structuring"
    assert poll(c, job_id, "done")["recipe"]["title"] == "Gajar ka halwa"
