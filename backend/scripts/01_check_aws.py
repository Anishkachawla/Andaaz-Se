"""Step 1 smoke test: is AWS set up correctly?  Run from backend/:  python scripts/01_check_aws.py

Checks, in order: credentials -> S3 bucket -> Transcribe access -> Bedrock model (via Strands).
Each failure prints what to fix.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import boto3  # noqa: E402

from app import config  # noqa: E402


def step(name, fn, hint):
    try:
        out = fn()
        print(f"  OK   {name}" + (f"  ->  {out}" if out else ""))
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  FAIL {name}\n       {type(e).__name__}: {e}\n       Fix: {hint}")
        return False


def main():
    print(f"Region: {config.AWS_REGION} | Bucket: {config.S3_BUCKET or '(not set)'} | "
          f"Language: {config.TRANSCRIBE_LANGUAGE}\n")
    ok = True

    ok &= step("AWS credentials",
               lambda: boto3.client("sts", region_name=config.AWS_REGION).get_caller_identity()["Arn"],
               "run `aws configure` with your IAM user's access key (see docs/SETUP.md step 3)")
    ok &= step("S3 bucket reachable",
               lambda: boto3.client("s3", region_name=config.AWS_REGION).head_bucket(Bucket=config.require_bucket()) and None,
               "create the bucket and put its exact name in .env as S3_BUCKET (step 4)")
    ok &= step("Transcribe access",
               lambda: boto3.client("transcribe", region_name=config.AWS_REGION).list_transcription_jobs(MaxResults=1) and None,
               "attach AmazonTranscribeFullAccess to your IAM user (step 3)")

    def bedrock():
        from app.agent import build_agent
        reply = build_agent()("Reply with just the Hindi word for 'carrot'.")
        return str(reply).strip()[:60]

    ok &= step("Bedrock model via Strands", bedrock,
               "enable model access in the Bedrock console and/or set BEDROCK_MODEL_ID in .env (step 5)")

    print("\nAll good - move on to step 6." if ok else "\nFix the FAIL lines above, then re-run.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
