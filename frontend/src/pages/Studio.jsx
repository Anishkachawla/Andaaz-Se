import { useEffect, useMemo, useRef, useState } from "react";
import { Copy, Logo, Printer, Upload } from "../components/Icons.jsx";
import Recorder from "../components/Recorder.jsx";
import Working from "../components/Working.jsx";
import RecipeCard from "../components/RecipeCard.jsx";
import Questions from "../components/Questions.jsx";
import { audioUrl, createJob, createSampleJob, getJob, resolveJob, retryJob } from "../lib/api.js";
import { SAMPLE, applyAnswers, fmtSize, fmtTime, recipeToText } from "../lib/format.js";

const ALLOWED = ["mp3", "mp4", "wav", "m4a", "webm", "ogg", "flac", "amr"];
const MAX_MB = 50;

function Header() {
  return (
    <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6 no-print">
      <a href="#/" aria-label="Andaaz Se home"><Logo /></a>
      <a href="#/" className="font-semibold underline underline-offset-4">Home</a>
    </header>
  );
}

// ------------------------------------------------------------------ input
function InputView() {
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const previewUrl = useMemo(() => (file ? URL.createObjectURL(file) : null), [file]);
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl]);

  function pick(f) {
    setError("");
    if (!f) return;
    const ext = f.name.split(".").pop().toLowerCase();
    if (!ALLOWED.includes(ext)) return setError(`.${ext} files aren't supported. Use ${ALLOWED.join(", ")}.`);
    if (f.size > MAX_MB * 1024 * 1024) return setError(`That file is ${fmtSize(f.size)}. The limit is ${MAX_MB} MB.`);
    setFile(f);
  }

  async function submit(fn) {
    setBusy(true);
    setError("");
    try {
      const { job_id } = await fn();
      window.location.hash = `#/studio/${job_id}`;
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-6xl px-4 pb-24 sm:px-6">
     <div className="max-w-4xl">
      <h1 className="text-4xl sm:text-6xl">Add the recording</h1>
      <p className="mt-3 max-w-xl text-xl">30 to 90 seconds is plenty. Hold the phone close and let her talk the way she always does.</p>

      {file ? (
        <div className="panel mt-8 p-6">
          <p className="font-semibold">{file.name} <span className="font-normal">({fmtSize(file.size)})</span></p>
          <audio controls src={previewUrl} className="mt-3 w-full" />
          <div className="mt-5 flex flex-wrap gap-4">
            <button type="button" className="btn btn-red" disabled={busy} onClick={() => submit(() => createJob(file))}>
              {busy ? "Uploading…" : "Make the recipe"}
            </button>
            <button type="button" className="btn btn-haldi" disabled={busy} onClick={() => setFile(null)}>Choose another</button>
          </div>
        </div>
      ) : (
        <div className="mt-8 grid gap-6 md:grid-cols-2">
          <section className="panel p-6" aria-labelledby="rec-h">
            <h2 id="rec-h" className="text-2xl">Record</h2>
            <p className="mb-4 mt-1 text-base">Use your microphone right here.</p>
            <Recorder onFile={setFile} disabled={busy} />
          </section>

          <section className="panel p-6" aria-labelledby="up-h">
            <h2 id="up-h" className="text-2xl">Upload</h2>
            <p className="mb-4 mt-1 text-base">A voice note or video you already have.</p>
            <label
              className="grid h-32 cursor-pointer place-items-center border-[3px] border-dashed border-ink bg-palak/30 px-4 text-center hover:bg-palak/50 focus-within:outline focus-within:outline-[3px] focus-within:outline-offset-2"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => { e.preventDefault(); pick(e.dataTransfer.files?.[0]); }}
            >
              <span className="flex flex-col items-center gap-2 font-semibold">
                <Upload width={28} height={28} />
                Drop a file here or click to choose
                <span className="text-sm font-normal">mp3, m4a, wav, mp4, webm up to {MAX_MB} MB</span>
              </span>
              <input type="file" className="sr-only" accept="audio/*,video/mp4,video/webm,.mp3,.m4a,.wav,.mp4,.webm,.ogg,.flac,.amr" onChange={(e) => pick(e.target.files?.[0])} />
            </label>
          </section>
        </div>
      )}

      {error && <p role="alert" className="mt-5 border-[3px] border-ink bg-mirch px-4 py-3 font-semibold text-white">{error}</p>}

      <p className="mt-10 text-lg">
        No recording handy?{" "}
        <button type="button" className="font-semibold underline underline-offset-4" disabled={busy} onClick={() => submit(createSampleJob)}>
          Run the built-in sample transcript
        </button>{" "}
        through the real pipeline, or{" "}
        <a href="#/sample" className="font-semibold underline underline-offset-4">open a ready-made sample recipe</a>.
      </p>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ error
function ErrorView({ error, onRetry }) {
  return (
    <div className="panel max-w-2xl p-6 sm:p-8" role="alert">
      <h2 className="text-3xl">That didn't work</h2>
      <p className="mt-3 break-words text-lg">{error.message}</p>
      <div className="mt-6 flex flex-wrap gap-4">
        {error.retryable && <button type="button" className="btn btn-red" onClick={onRetry}>Try the recipe step again</button>}
        <a href="#/studio" className="btn btn-haldi">Start over</a>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ main
export default function Studio({ jobId, sample }) {
  const [job, setJob] = useState(sample ? { ...SAMPLE, has_audio: false } : null);
  const [status, setStatus] = useState("transcribing");
  const [error, setError] = useState(null);
  const [netError, setNetError] = useState("");
  const [updating, setUpdating] = useState(false);
  const [answers, setAnswers] = useState({});
  const [notice, setNotice] = useState(null);
  const [nonce, setNonce] = useState(0);
  const updatingRef = useRef(false);
  const audioRef = useRef(null);
  const stopRef = useRef(null);

  useEffect(() => { updatingRef.current = updating; }, [updating]);

  // Poll the backend until the job is done (also used while a resolve is running).
  useEffect(() => {
    if (!jobId) return;
    let stop = false;
    let timer;
    async function tick() {
      try {
        const j = await getJob(jobId);
        if (stop) return;
        setNetError("");
        if (j.status === "done") {
          setJob(j);
          setError(null);
          if (j.resolve_error) setNotice({ kind: "error", text: `Couldn't update the recipe: ${j.resolve_error}` });
          else if (updatingRef.current) { setNotice({ kind: "ok", text: "Recipe updated with your answers." }); setAnswers({}); }
          setUpdating(false);
          return;
        }
        if (j.status === "failed") { setError({ message: j.error, retryable: true }); return; }
        if (j.status === "resolving") setUpdating(true);
        else setStatus(j.status);
        timer = setTimeout(tick, 1500);
      } catch (e) {
        if (stop) return;
        if (e.status === 404) { setError({ message: "We can't find that recipe. It may have been cleared.", retryable: false }); return; }
        setNetError(e.message);
        timer = setTimeout(tick, 3000);
      }
    }
    tick();
    return () => { stop = true; clearTimeout(timer); };
  }, [jobId, nonce]);

  useEffect(() => {
    if (!notice) return;
    const id = setTimeout(() => setNotice(null), 5000);
    return () => clearTimeout(id);
  }, [notice]);

  const setAnswer = (id, value) => setAnswers((a) => ({ ...a, [id]: value }));

  function replay(ts) {
    const a = audioRef.current;
    if (!a) return;
    a.currentTime = Math.max(0, ts - 1.5);
    a.play().catch(() => {});
    clearTimeout(stopRef.current);
    stopRef.current = setTimeout(() => a.pause(), 7000);
  }

  function acceptEstimates() {
    const merged = { ...answers };
    for (const f of job.recipe.ambiguities || []) {
      if (!f.resolved_answer && f.suggested_default && !(merged[f.id] || "").trim()) merged[f.id] = `${f.suggested_default} (estimate)`;
    }
    setAnswers(merged);
    submitAnswers(merged);
  }

  async function submitAnswers(source = answers) {
    const clean = Object.fromEntries(Object.entries(source).filter(([, v]) => v.trim()));
    if (!Object.keys(clean).length) return;
    setUpdating(true);
    if (sample) {
      setTimeout(() => {
        setJob((j) => ({ ...j, recipe: applyAnswers(j.recipe, clean) }));
        setAnswers({});
        setUpdating(false);
        setNotice({ kind: "ok", text: "Recipe updated with your answers." });
      }, 700);
      return;
    }
    try {
      await resolveJob(jobId, clean);
      setNonce((n) => n + 1);
    } catch (e) {
      setUpdating(false);
      setNotice({ kind: "error", text: e.message });
    }
  }

  async function retry() {
    try {
      await retryJob(jobId);
      setError(null);
      setStatus("structuring");
      setNonce((n) => n + 1);
    } catch (e) {
      setError({ message: e.message, retryable: false });
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(recipeToText(job.recipe));
      setNotice({ kind: "ok", text: "Recipe copied." });
    } catch {
      setNotice({ kind: "error", text: "Couldn't copy. Use Print instead." });
    }
  }

  // ---- which screen
  let body;
  if (error) body = <div className="mx-auto max-w-6xl px-4 pb-24 sm:px-6"><ErrorView error={error} onRetry={retry} /></div>;
  else if (job) {
    body = (
      <div className="mx-auto max-w-6xl px-4 pb-24 sm:px-6">
        {sample && (
          <p className="no-print mb-6 border-[3px] border-ink bg-kesar px-4 py-3 font-semibold">
            This is a sample recipe, not made from a recording. Answer the questions on the right to see how it updates.
          </p>
        )}
        <div className="no-print mb-6 flex flex-wrap items-center justify-between gap-3">
          <a href="#/studio" className="btn btn-haldi btn-sm">New recipe</a>
          <div className="flex gap-3">
            <button type="button" className="btn btn-haldi btn-sm" onClick={copy}><Copy width={16} height={16} /> Copy</button>
            <button type="button" className="btn btn-haldi btn-sm" onClick={() => window.print()}><Printer width={16} height={16} /> Print</button>
          </div>
        </div>

        <div className={`grid items-start gap-8 lg:grid-cols-[1fr_380px] ${updating ? "opacity-90" : ""}`} aria-busy={updating}>
          <div className="space-y-8">
            <RecipeCard recipe={job.recipe} onReplay={job.has_audio ? replay : null} />
            {job.transcript?.length > 0 && (
              <details className="panel no-print p-5">
                <summary className="cursor-pointer text-xl font-semibold">Transcript</summary>
                <ul className="mt-4 space-y-2">
                  {job.transcript.map((s, i) => (
                    <li key={i} className="grid grid-cols-[3.5rem_1fr] gap-3">
                      {job.has_audio ? (
                        <button type="button" className="text-left font-semibold tabular-nums underline underline-offset-2" onClick={() => replay(s.start)}>{fmtTime(s.start)}</button>
                      ) : (
                        <span className="font-semibold tabular-nums">{fmtTime(s.start)}</span>
                      )}
                      <span className="font-display text-lg leading-snug">{s.text}</span>
                    </li>
                  ))}
                </ul>
              </details>
            )}
          </div>
          <aside className="lg:sticky lg:top-6">
            <Questions
              flags={job.recipe.ambiguities || []}
              answers={answers}
              setAnswer={setAnswer}
              onReplay={replay}
              onSubmit={submitAnswers}
              onAcceptEstimates={acceptEstimates}
              updating={updating}
              canReplay={job.has_audio}
            />
          </aside>
        </div>
        {job.has_audio && <audio ref={audioRef} src={audioUrl(jobId)} preload="metadata" />}
      </div>
    );
  } else if (jobId) {
    body = (
      <div className="mx-auto max-w-6xl px-4 pb-24 sm:px-6">
        <Working status={status} />
        {netError && <p role="alert" className="mt-4 max-w-2xl font-semibold text-mirch">{netError} Trying again…</p>}
      </div>
    );
  } else {
    body = <InputView />;
  }

  return (
    <div className="min-h-screen">
      <Header />
      <main>{body}</main>
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-6 z-50 flex justify-center px-4 no-print">
        {notice && (
          <p className={`pointer-events-auto border-[3px] border-ink px-5 py-3 font-semibold shadow-hard-sm ${notice.kind === "ok" ? "bg-palak" : "bg-mirch text-white"}`}>
            {notice.text}
          </p>
        )}
      </div>
    </div>
  );
}
