"""The shape of a recipe. The Strands agent is forced to return exactly this (Pydantic schema).

The key idea for the hackathon's "hard part": a transcript can't capture gestures, so every
vague quantity ("thoda sa", "andaaz se", "itna sa") becomes an AmbiguityFlag instead of a
made-up number. The user (or dadi) resolves it, and the recipe is regenerated.
"""
from typing import Optional

from pydantic import BaseModel, Field


class Segment(BaseModel):
    """One timestamped chunk of the transcript."""
    start: float
    end: float
    text: str


class Ingredient(BaseModel):
    name: str = Field(description="Ingredient name in English, with the Hindi name in brackets if she used one, e.g. 'carrots (gajar)'")
    quantity: Optional[str] = Field(default=None, description="Exact quantity ONLY if she stated one, e.g. '1 kg', '1 pinch'. null if she gave none or it is vague. Never invent a number.")
    quantity_is_vague: bool = Field(default=False, description="True if she used a vague/gestural amount like 'thoda sa', 'andaaz se', 'itna sa'")
    heard_phrase: Optional[str] = Field(default=None, description="Her exact words about the amount, in the original script")
    timestamp: Optional[float] = Field(default=None, description="Seconds into the recording where she mentions it")


class Step(BaseModel):
    order: int
    instruction: str = Field(description="Clear instruction a first-time cook can follow")
    sensory_cue: Optional[str] = Field(default=None, description="The look/smell/sound/texture cue she gives for this step, e.g. 'carrots turn a deeper colour and ghee leaves the sides'. Preserve it faithfully.")
    heat: Optional[str] = Field(default=None, description="Heat level if mentioned: low / medium / high")
    timestamp: Optional[float] = Field(default=None, description="Seconds into the recording")
    source_quote: Optional[str] = Field(default=None, description="Her original words this step is based on")


class AmbiguityFlag(BaseModel):
    id: str = Field(description="Short unique id like 'a1', 'a2'")
    timestamp: Optional[float] = Field(default=None, description="Seconds into the recording, so the user can replay that moment")
    heard_phrase: str = Field(description="What she said, in the original script")
    about: str = Field(description="What is unclear, e.g. 'how much milk'")
    likely_gesture: bool = Field(default=False, description="True if the phrase points at something visual ('itna', 'aise', 'yeh wala') that the audio can't capture")
    question: str = Field(description="A plain question to ask the cook or dadi to resolve it")
    suggested_options: list[str] = Field(default_factory=list, description="2-4 sensible concrete choices, e.g. ['1 cup', '1.5 cups', '2 cups']")
    suggested_default: Optional[str] = Field(default=None, description="Your best estimate of the likeliest amount. MUST be exactly one of suggested_options. It is only an estimate, never presented as her words.")
    suggestion_basis: Optional[str] = Field(default=None, description="One short line on why, using amounts she did state, e.g. 'usual for 1 kg of carrots'")
    resolved_answer: Optional[str] = Field(default=None, description="Filled in after the user answers")


class Recipe(BaseModel):
    title: str
    summary: str = Field(description="One or two lines describing the dish")
    servings: Optional[str] = None
    ingredients: list[Ingredient]
    steps: list[Step]
    ambiguities: list[AmbiguityFlag] = Field(default_factory=list)
    cook_notes: list[str] = Field(default_factory=list, description="Extra tips or sayings from her that don't fit a step, e.g. 'taste and adjust sweetness'")
