# Andaaz Se: setup, step by step

Goal of this page: get from zero to "audio file in, recipe JSON out" on your own machine.
Each step says **what** you're doing and **why**.

```
 recording (mp3/mp4)
        |  upload
        v
   [ S3 bucket ]  --->  [ Amazon Transcribe ]  --->  transcript.json (words + timestamps, in S3)
                                                              |
                                                              v
                                          [ Strands Agent + Amazon Bedrock model ]
                                                              |
                                              Recipe JSON (steps, cues, AMBIGUITY FLAGS)
                                                              |
                                                              v
                                              FastAPI  <---->  React UI (next phase)
```

- **S3** = file storage in the cloud. Holds audio, transcripts, recipes.
- **Transcribe** = speech-to-text service. Hindi is `hi-IN`.
- **Bedrock** = AWS's hosted AI models (you call them over an API, nothing to install).
- **Strands Agents** = AWS's open-source Python SDK that wraps a model into an "agent".
- **IAM** = AWS's permissions system. Your code runs *as* an IAM user.

---

## 0. Install the basics
- Python 3.10+ (`python --version`), Git, VS Code, and the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) (`aws --version`).

## 1. Fresh GitHub repo (do this first)
The hackathon checks your commit history against the event dates, so the repo must start **now**.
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
Commit often from here on (small commits with real messages look good to judges).

## 2. AWS account
1. Sign up at <https://aws.amazon.com/free/> (new accounts get up to $200 credits; pick the **Free plan** if it's offered). A card is needed to verify the account.
2. Sign in to the console and set the region (top-right) to **N. Virginia (us-east-1)**. Stay in this one region for everything.

## 3. IAM user + credentials (so your code can talk to AWS)
Never use the root account for coding.
1. Console -> **IAM** -> Users -> **Create user** (name: `andaaz-dev`).
2. Attach policies directly: `AmazonS3FullAccess`, `AmazonTranscribeFullAccess`, `AmazonBedrockFullAccess`.
3. Open the user -> **Security credentials** -> **Create access key** -> use case "Command Line Interface".
4. In a terminal: `aws configure` -> paste the Access Key ID and Secret, region `us-east-1`, output `json`.
5. Never paste these keys into code or commit them. (`.env` and `~/.aws` are not in the repo.) Delete the key after the hackathon.

Check: `aws sts get-caller-identity` prints your user.

## 4. S3 bucket
Console -> **S3** -> Create bucket -> name must be globally unique (e.g. `andaaz-se-<yourname>-2026`), region us-east-1, keep **Block all public access ON**.
Or: `aws s3 mb s3://YOUR-BUCKET-NAME --region us-east-1`

## 5. Bedrock model access
1. Console (us-east-1) -> **Amazon Bedrock** -> Model catalog.
2. Open a Claude Sonnet model (the Strands default is `global.anthropic.claude-sonnet-4-6`) and try it in the Playground. Anthropic models may ask you to submit a short use-case form the first time.
3. If a model is unavailable to you, pick any other text model you *can* use (e.g. an Amazon Nova model), copy its **model ID / inference profile ID**, and put it in `.env` as `BEDROCK_MODEL_ID`.

## 6. Python environment
```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
```
Open `.env` and set `S3_BUCKET=` to your bucket name.

## 7. Run the smoke tests (in order)
```bash
pytest -q                                   # offline tests, no AWS. Should say 5 passed.
python scripts/01_check_aws.py              # credentials, bucket, Transcribe, Bedrock. Every line must say OK.
python scripts/03_recipe_from_transcript.py # agent on the built-in sample transcript (needs only Bedrock)
python scripts/02_transcribe_cli.py my_clip.mp3   # your own audio -> transcript (S3 + Transcribe)
python scripts/03_recipe_from_transcript.py out/transcript.json   # ...then recipe from it
```
Record `my_clip.mp3` on your phone: 30-90 seconds of someone narrating a recipe in Hindi/Hinglish, using phrases like "thoda sa", "andaaz se", "itna sa". Add timing words and cues ("jab rang gehra ho jaye").

## 8. Start the API
```bash
uvicorn app.main:app --reload --port 8000
```
Open <http://localhost:8000/docs>, which gives a free interactive page to try every endpoint.

---

## Troubleshooting
| Symptom | Likely cause |
|---|---|
| `NoCredentialsError` | step 3 `aws configure` not done in this terminal/user |
| `AccessDeniedException` from Bedrock | model access not enabled (step 5) or wrong region |
| `ValidationException ... model identifier is invalid` | set `BEDROCK_MODEL_ID` to an ID from your console |
| `The specified bucket does not exist` | typo in `S3_BUCKET`, or bucket is in another region |
| Transcribe job `FAILED` | unsupported file format, or the file is silent/corrupt |
| Hindi comes out in English letters or odd words | try `TRANSCRIBE_LANGUAGE=en-IN`, or record closer to the mic |
