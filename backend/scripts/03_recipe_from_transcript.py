"""Step 3: transcript -> Strands agent -> structured recipe.
Run from backend/:
    python scripts/03_recipe_from_transcript.py                      # uses samples/sample_transcript.json
    python scripts/03_recipe_from_transcript.py out/transcript.json  # uses your own Transcribe output
Only needs the LLM (Ollama locally / Bedrock on AWS), so you can test the agent on its own.
On CPU a local 8B model takes a few minutes: that's normal.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import agent, transcribe  # noqa: E402


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/sample_transcript.json")
    segments = transcribe.parse_segments(json.loads(path.read_text(encoding="utf-8")))
    print(f"{len(segments)} segments from {path}\n")

    recipe = agent.extract_recipe(segments)

    print(f"# {recipe.title}\n{recipe.summary}\n")
    print("INGREDIENTS")
    for i in recipe.ingredients:
        flag = "  [VAGUE]" if i.quantity_is_vague else ""
        print(f"  - {i.quantity or '?'} {i.name}{flag}")
    print("\nSTEPS")
    for s in recipe.steps:
        print(f"  {s.order}. {s.instruction}")
        if s.sensory_cue:
            print(f"     cue: {s.sensory_cue}")
    print("\nNEEDS YOUR ANSWER (gestures the mic couldn't capture)")
    for a in recipe.ambiguities:
        print(f"  [{a.id}] @{a.timestamp}s  she said: {a.heard_phrase}\n       {a.question}  options: {a.suggested_options}")

    Path("out").mkdir(exist_ok=True)
    Path("out/recipe.json").write_text(recipe.model_dump_json(indent=2), encoding="utf-8")
    print("\nSaved out/recipe.json")


if __name__ == "__main__":
    main()
