# Winter Hacks submission kit

Deadline: Sunday Dec 20, midnight IST. Aim to submit Sunday evening.
You submit three things: a public GitHub repo, a demo video under 3 minutes (YouTube, public or unlisted), and a short writeup.

## Before you record: pre-run everything
On a CPU laptop the models take minutes. Process your demo clip once beforehand, so the recipe is ready, and record the screen while you click through the finished job (`#/studio/<id>` resumes it). Show the progress screen briefly by starting a short clip, then cut to the finished one. Do not fake results: say in the video that the wait is shortened.

## 3-minute video script
| Time | Show | Say |
|---|---|---|
| 0:00-0:20 | Landing page, the bowl filling to different levels | Who it is for: anyone with a grandparent whose recipes live only in their head. "Thoda sa" means a different amount every time. |
| 0:20-0:50 | Studio page, record 20 seconds live or upload the clip | The recording goes in. Everything runs on this laptop. |
| 0:50-1:20 | Terminal or code: `agent.py` and `models.py` | Where AWS fits: the agent is built with Strands Agents, AWS's open-source SDK. Show `Agent(...)` and `structured_output(Recipe, ...)`. The model is forced to return a typed recipe. |
| 1:20-2:10 | The finished recipe | Steps keep her look-and-smell cues. Show the red "? amount" items and the questions panel. Press replay on one so the judges hear her say it. |
| 2:10-2:40 | Answer two questions, press Update | The agent rewrites the recipe with the real amounts. Show the toast and the green confirmed items. |
| 2:40-3:00 | Landing page, closing section | Open source, no account, no bill. Possible next step: a second language. |

## Writeup template (copy into the form)
**Problem.** Family recipes are passed down as running commentary: "add a little ghee, wait till the colour deepens, pour milk this much." Written down, the cues and gestures are lost.

**What we built.** Andaaz Se turns a recording of someone cooking in Hindi or Hinglish into a recipe a first-timer can follow. It keeps her sensory cues on each step. Every vague amount ("thoda sa", "andaaz se") is flagged with the exact moment to replay instead of guessed. The cook answers, and the recipe is rewritten with the real amounts.

**How it works.** faster-whisper (Hindi speech-to-text with word timestamps) -> a Strands Agents agent with a Pydantic recipe schema, served by a local Ollama model -> FastAPI -> React.

**Where AWS fits.** The agent is built with Strands Agents, AWS's open-source agent SDK. The same code can run on Amazon Bedrock by setting `BACKEND=aws`.

**AI tools used.** List every AI coding tool you used (for example Claude) here. The rules ask for it.

## Final checklist
- [ ] Repo is public, commits start on or after Dec 17, 8 AM IST
- [ ] README explains how to run it (`docs/SETUP.md`)
- [ ] No secrets committed (`.env` is ignored; check `git status`)
- [ ] Video is under 3:00, shows Strands code, and plays when signed out of YouTube
- [ ] Writeup lists AI tools used
- [ ] Student verification is done (bit.ly/abc-verify)
- [ ] Submitted before midnight IST Sunday, with time to spare
