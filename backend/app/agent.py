"""The Strands agent: transcript in, structured Recipe out.

Strands Agents is AWS's open-source SDK for building AI agents. An Agent = a model (here, a
Bedrock model) + a system prompt (+ optional tools). `agent.structured_output(Recipe, prompt)`
forces the model to answer in exactly our Pydantic schema, so we get typed data, not free text.
"""
from strands import Agent
from strands.models import BedrockModel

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
   - set `likely_gesture` true when she points at something visual ("itna", "aise", "yeh", "dekho").
   Do not silently guess. Flag it.
4. Write instructions in simple English, keep Hindi food words (e.g. kaddukas, kadhai, ghee) and add a
   short English gloss the first time. Order steps exactly as she cooks.
5. Put tips that are not a step (e.g. "adjust sweetness to taste") in `cook_notes`.
6. Use the timestamps from the transcript (seconds) for ingredients, steps and flags.
"""

RESOLVE_PROMPT = """Below is a recipe JSON and the answers a person gave to its ambiguity questions.
Update the recipe: replace vague quantities with the given answers, write them into each affected
step's instruction, set `resolved_answer` on every answered flag (keep unanswered flags as they are),
set `quantity_is_vague` false for answered ingredients, and keep everything else (especially the
sensory cues) unchanged."""


def build_agent() -> Agent:
    kwargs = {"region_name": config.AWS_REGION, "temperature": 0.2}
    if config.BEDROCK_MODEL_ID:
        kwargs["model_id"] = config.BEDROCK_MODEL_ID
    model = BedrockModel(**kwargs)
    # callback_handler=None => don't print the model's tokens to the console
    return Agent(model=model, system_prompt=SYSTEM_PROMPT, callback_handler=None)


def extract_recipe(segments: list[Segment]) -> Recipe:
    prompt = "Transcript of the recording:\n\n" + segments_to_prompt(segments)
    return build_agent().structured_output(Recipe, prompt)


def resolve_ambiguities(recipe: Recipe, answers: dict[str, str]) -> Recipe:
    answered = "\n".join(f"- {flag_id}: {text}" for flag_id, text in answers.items() if text.strip())
    prompt = f"{RESOLVE_PROMPT}\n\nRECIPE:\n{recipe.model_dump_json(indent=2)}\n\nANSWERS:\n{answered}"
    return build_agent().structured_output(Recipe, prompt)
