# Andaaz Se

Turn your dadi's running cooking commentary into a recipe a first-timer can follow, and keep the
cues that matter ("when the carrots turn a deeper colour, add the milk").

Built for **Winter Hacks** (WeMakeDevs x AWS Builder Center) with **Amazon S3, Amazon Transcribe,
Amazon Bedrock and Strands Agents**.

## The hard part: "thoda sa" comes with a gesture the microphone can't capture
We don't guess. Every vague or gestural amount becomes an **ambiguity flag** with the timestamp,
her exact words, a plain question and concrete options. The cook answers, the agent rewrites the
recipe with the real quantities. Nothing is invented.

## How it works
1. Upload a recording -> **S3**
2. **Amazon Transcribe** (Hindi) returns word-level timestamps
3. A **Strands agent** on **Amazon Bedrock** returns a typed `Recipe` (ingredients, steps, sensory cues, ambiguity flags)
4. User answers the flagged questions -> agent produces the final recipe

## Run it
See [docs/SETUP.md](docs/SETUP.md).

## Layout
```
backend/app/       config, models (schema), storage (S3), transcribe, agent (Strands), main (FastAPI)
backend/scripts/   01_check_aws, 02_transcribe_cli, 03_recipe_from_transcript
backend/samples/   sample Hindi transcript for testing without audio
backend/tests/     offline tests
```
