import { Check, Play } from "./Icons.jsx";
import { fmtTime } from "../lib/format.js";

// One card per flagged vague amount. Answered ones collapse to a single line.
export default function Questions({ flags, answers, setAnswer, onReplay, onSubmit, onAcceptEstimates, updating, canReplay }) {
  const open = flags.filter((f) => !f.resolved_answer);
  const done = flags.filter((f) => f.resolved_answer);
  const ready = open.some((f) => (answers[f.id] || "").trim());
  const withEstimate = open.filter((f) => f.suggested_default);

  if (flags.length === 0) {
    return (
      <div className="panel p-5">
        <h2 className="text-2xl">No guesses needed</h2>
        <p className="mt-2">Every amount in this recording was clear, so there's nothing to ask.</p>
      </div>
    );
  }

  return (
    <section className="panel p-5 no-print" aria-labelledby="q-title">
      <h2 id="q-title" className="text-2xl">
        {open.length > 0 ? `${open.length} amount${open.length > 1 ? "s" : ""} to confirm` : "All amounts confirmed"}
      </h2>
      <p className="mt-1 text-base">These were said with a gesture or “thoda sa”. Replay the moment, then pick an amount.</p>

      {withEstimate.length > 0 && (
        <div className="mt-4 border-[3px] border-dashed border-ink bg-palak/30 p-3">
          <button type="button" className="btn btn-sage w-full" disabled={updating} onClick={onAcceptEstimates}>
            Accept our estimates for all {withEstimate.length}
          </button>
          <p className="mt-2 text-sm">Estimates are our best guess from the amounts she did say. They are marked “(estimate)” in the recipe. Or answer each one yourself below.</p>
        </div>
      )}

      <ul className="mt-5 space-y-5">
        {open.map((f) => (
          <li key={f.id} className="border-[3px] border-ink bg-white/40 p-4">
            <div className="flex items-start justify-between gap-3">
              <p className="font-display text-2xl leading-tight text-mirch">{f.heard_phrase}</p>
              {canReplay && f.timestamp != null && (
                <button type="button" className="btn btn-haldi btn-sm shrink-0" onClick={() => onReplay(f.timestamp)} aria-label={`Replay ${f.about} at ${fmtTime(f.timestamp)}`}>
                  <Play width={14} height={14} /> {fmtTime(f.timestamp)}
                </button>
              )}
            </div>
            <p className="mt-2 font-semibold leading-snug">{f.question}</p>
            {f.likely_gesture && <p className="mt-1 text-base">She probably showed this with her hand or a bowl.</p>}
            {f.suggested_default && (
              <p className="mt-1 text-base">
                <span className="font-semibold">Our estimate: {f.suggested_default}.</span>
                {f.suggestion_basis ? ` ${f.suggestion_basis[0].toUpperCase()}${f.suggestion_basis.slice(1)}.` : ""}
              </p>
            )}

            <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label={`Options for ${f.about}`}>
              {f.suggested_options.map((o) => (
                <button key={o} type="button" className={`chip ${o === f.suggested_default ? "!border-dashed" : ""}`} aria-pressed={answers[f.id] === o} onClick={() => setAnswer(f.id, answers[f.id] === o ? "" : o)}>
                  {o}{o === f.suggested_default && <span className="ml-1 text-sm font-normal">(estimate)</span>}
                </button>
              ))}
            </div>
            <label className="mt-3 block text-base">
              <span className="font-semibold">Or type your own</span>
              <input
                type="text"
                value={answers[f.id] || ""}
                onChange={(e) => setAnswer(f.id, e.target.value)}
                placeholder="e.g. 3 tablespoons"
                className="mt-1 w-full border-[3px] border-ink bg-haldi px-3 py-2 text-lg"
              />
            </label>
          </li>
        ))}

        {done.map((f) => (
          <li key={f.id} className="flex items-center gap-3 border-[3px] border-ink bg-palak px-4 py-2">
            <Check className="shrink-0" />
            <p className="leading-snug"><span className="font-semibold">{f.about}:</span> {f.resolved_answer}</p>
          </li>
        ))}
      </ul>

      {open.length > 0 && (
        <button type="button" className="btn btn-red mt-6 w-full" disabled={!ready || updating} onClick={() => onSubmit()}>
          {updating ? "Rewriting the recipe…" : "Update the recipe"}
        </button>
      )}
    </section>
  );
}
