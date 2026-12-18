"""Step 1 smoke test: is everything installed and reachable?  Run from backend/:  python scripts/01_check_setup.py

BACKEND=local (default): checks faster-whisper, the Ollama server, that your model is pulled, and
that the Strands agent can get a reply from it.
BACKEND=aws: checks credentials, S3, Transcribe, Bedrock.
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402


def step(name, fn, hint):
    try:
        out = fn()
        print(f"  OK   {name}" + (f"  ->  {out}" if out else ""))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL {name}\n       {type(e).__name__}: {e}\n       Fix: {hint}")
        return False


def agent_reply():
    from app.agent import build_agent

    return str(build_agent()("Reply with just the Hindi word for 'carrot'.")).strip()[:60]


def check_local():
    def whisper_import():
        import faster_whisper
        return f"faster-whisper {faster_whisper.__version__}, model '{config.WHISPER_MODEL}' (downloads on first use)"

    def ollama_up():
        with urllib.request.urlopen(config.OLLAMA_HOST + "/api/tags", timeout=5) as r:
            models = [m["name"] for m in json.load(r)["models"]]
        if not any(m == config.OLLAMA_MODEL or m.startswith(config.OLLAMA_MODEL + ":") or
                   m.split(":")[0] == config.OLLAMA_MODEL.split(":")[0] and ":" not in config.OLLAMA_MODEL
                   for m in models):
            raise RuntimeError(f"model '{config.OLLAMA_MODEL}' not pulled. You have: {models or 'none'}")
        return f"server up, '{config.OLLAMA_MODEL}' available"

    ok = step("faster-whisper installed", whisper_import, "pip install -r requirements.txt")
    ok &= step("Ollama server + model", ollama_up,
               f"install Ollama from ollama.com, make sure it's running, then: ollama pull {config.OLLAMA_MODEL}")
    ok &= step("Strands agent -> Ollama reply (first call is slow: model loads into RAM)", agent_reply,
               "check OLLAMA_MODEL in .env matches `ollama list`")
    return ok


def check_aws():
    import boto3

    ok = step("AWS credentials",
              lambda: boto3.client("sts", region_name=config.AWS_REGION).get_caller_identity()["Arn"],
              "run `aws configure`")
    ok &= step("S3 bucket reachable",
               lambda: boto3.client("s3", region_name=config.AWS_REGION).head_bucket(Bucket=config.require_bucket()) and None,
               "set S3_BUCKET in .env")
    ok &= step("Transcribe access",
               lambda: boto3.client("transcribe", region_name=config.AWS_REGION).list_transcription_jobs(MaxResults=1) and None,
               "attach AmazonTranscribeFullAccess")
    ok &= step("Bedrock model via Strands", agent_reply, "enable model access / set BEDROCK_MODEL_ID")
    return ok


def main():
    print(f"BACKEND={config.BACKEND}\n")
    ok = check_local() if config.IS_LOCAL else check_aws()
    print("\nAll good - move on to the next step." if ok else "\nFix the FAIL lines above, then re-run.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
