import { useEffect, useState } from "react";
import { Check } from "./Icons.jsx";

const STAGES = [
  { key: "transcribing", title: "Listening to the recording", hint: "Turning speech into text with timestamps." },
  { key: "structuring", title: "Reading it like a cook", hint: "Pulling out ingredients, steps and look-for cues, and flagging every vague amount." },
];

export default function Working({ status }) {
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const id = setInterval(() => setElapsed((n) => n + 1), 1000);
    return () => clearInterval(id);
  }, []);
  const current = Math.max(0, STAGES.findIndex((s) => s.key === status));

  return (
    <div className="panel max-w-2xl p-6 sm:p-8" role="status" aria-live="polite">
      <div className="flex items-center gap-5">
        <svg width="64" height="64" viewBox="0 0 64 64" className="animate-stir shrink-0" aria-hidden="true">
          <circle cx="32" cy="32" r="26" fill="none" stroke="#2A2813" strokeOpacity=".2" strokeWidth="8" />
          <path d="M32 6a26 26 0 0126 26" fill="none" stroke="#B93636" strokeWidth="8" strokeLinecap="round" />
        </svg>
        <div>
          <h2 className="text-3xl">Working on it</h2>
          <p className="text-base">{elapsed}s so far</p>
        </div>
      </div>

      <ol className="mt-6 space-y-4">
        {STAGES.map((s, i) => {
          const state = i < current ? "done" : i === current ? "active" : "todo";
          return (
            <li key={s.key} className={`flex gap-4 ${state === "todo" ? "opacity-50" : ""}`}>
              <span className={`mt-1 grid h-7 w-7 shrink-0 place-items-center rounded-full border-[3px] border-ink ${state === "done" ? "bg-palak" : state === "active" ? "bg-kesar" : "bg-haldi"}`}>
                {state === "done" && <Check width={14} height={14} />}
              </span>
              <div>
                <p className="text-xl font-semibold">{s.title}</p>
                {state === "active" && <p className="text-base">{s.hint}</p>}
              </div>
            </li>
          );
        })}
      </ol>

      <p className="mt-6 border-t-[3px] border-dashed border-ink pt-4 text-base">
        On a laptop without a graphics card this can take a few minutes. You can leave this page open. It picks up where it left off if you refresh.
      </p>
    </div>
  );
}
