"""The Strands agent: transcript in, structured Recipe out.

Strands Agents is AWS's open-source SDK for building AI agents. An Agent = a model + a system
prompt (+ optional tools). `agent.structured_output(Recipe, prompt)` forces the model to answer in
exactly our Pydantic schema, so we get typed data, not free text.

The model is pluggable: Ollama (local, default) or Amazon Bedrock. Same agent code either way.
"""
from strands import Agent

from . import config
from .models import Recipe, Segment
from .transcribe import segments_to_prompt

SYSTEM_PROMPT = """You turn an Indian grandmother's (dadi's) running cooking commentary into a recipe a
first-time cook can follow. The input is an automatic Hindi/Hinglish transcript with timestamps; it may
contain recognition errors, so use context to repair obvious mistakes.

RULES
1. Keep what matters: preserve every sensory cue she gives (colour, smell, sound, texture, how the ghee
   behaves, when to stop) in the step's `sensory_cue`. These cues are more important than timings.
2. NEVER invent quantities. Only fill `quantity` if she actually said one ("ek kilo", "ek chutki").
   Standard units like chutki (= 1 pinch) are fine.
3. Vague or gestural amounts ("thoda sa", "andaaz se", "itna sa", "bas aise", "jitna chahiye") are the hard
   part: the microphone cannot capture the gesture that went with them. For each one:
   - set `quantity_is_vague` on the ingredient and keep her words in `heard_phrase`;
   - add an AmbiguityFlag with the timestamp, a plain `question` to ask dadi/the cook, and 2-4 concrete
     `suggested_options` that are reasonable for the dish;
   - set `likely_gesture` true when she points at something visual ("itna", "aise", "yeh", "dekho");
   - also give `suggested_default`: your best estimate of the likeliest amount, chosen from your
     `suggested_options`, scaled to the quantities she DID state (for example, typical ghee for 1 kg of
     carrots), plus a one-line `suggestion_basis`. It is an estimate for the cook to accept or change.
   Never put an estimate in `quantity`, and never present it as something she said. Flag it.
4. Write instructions in simple English, keep Hindi food words (e.g. kaddukas, kadhai, ghee) and add a
   short English gloss the first time. Order steps exactly as she cooks.
5. Put tips that are not a step (e.g. "adjust sweetness to taste") in `cook_notes`.
6. Use the timestamps from the transcript (seconds) for ingredients, steps and flags.
7. Give every AmbiguityFlag a unique id: a1, a2, a3, ...
"""

RESOLVE_PROMPT = """Below is a recipe JSON and the answers a person gave to its ambiguity questions.
Update the recipe: replace vague quantities with the given answers, write them into each affected
step's instruction, set `resolved_answer` on every answered flag (keep unanswered flags as they are),
set `quantity_is_vague` false for answered ingredients, and keep everything else (especially the
sensory cues) unchanged."""

ATTEMPTS = 3  # small local models sometimes return invalid JSON; retry before giving up


def build_model():
    if config.IS_LOCAL:
        from strands.models.ollama import OllamaModel

        return OllamaModel(host=config.OLLAMA_HOST, model_id=config.OLLAMA_MODEL, temperature=0.2)
    from strands.models import BedrockModel

    kwargs = {"region_name": config.AWS_REGION, "temperature": 0.2}
    if config.BEDROCK_MODEL_ID:
        kwargs["model_id"] = config.BEDROCK_MODEL_ID
    return BedrockModel(**kwargs)


def build_agent() -> Agent:
    # callback_handler=None => don't print the model's tokens to the console
    return Agent(model=build_model(), system_prompt=SYSTEM_PROMPT, callback_handler=None)


def _structured(prompt: str) -> Recipe:
    last: Exception | None = None
    for _ in range(ATTEMPTS):
        try:
            return build_agent().structured_output(Recipe, prompt)  # fresh agent => clean history
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(f"Model failed to return a valid recipe after {ATTEMPTS} tries: {last}")


def extract_recipe(segments: list[Segment]) -> Recipe:
    return _structured("Transcript of the recording:\n\n" + segments_to_prompt(segments))


def resolve_ambiguities(recipe: Recipe, answers: dict[str, str]) -> Recipe:
    answered = "\n".join(f"- {flag_id}: {text}" for flag_id, text in answers.items() if text.strip())
    return _structured(f"{RESOLVE_PROMPT}\n\nRECIPE:\n{recipe.model_dump_json(indent=2)}\n\nANSWERS:\n{answered}")
