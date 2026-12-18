import { Leaf, Play } from "./Icons.jsx";
import { fmtTime } from "../lib/format.js";

function Replay({ ts, onReplay, label }) {
  if (!onReplay || ts == null) return null;
  return (
    <button type="button" onClick={() => onReplay(ts)} className="inline-flex items-center gap-1 border-2 border-ink bg-haldi px-2 text-sm font-semibold hover:bg-kesar no-print" aria-label={`${label} at ${fmtTime(ts)}`}>
      <Play width={12} height={12} /> {fmtTime(ts)}
    </button>
  );
}

export default function RecipeCard({ recipe, onReplay }) {
  return (
    <article className="panel p-5 sm:p-8">
      <h2 className="text-4xl sm:text-5xl">{recipe.title}</h2>
      <p className="mt-3 max-w-prose text-xl">{recipe.summary}</p>
      {recipe.servings && <p className="mt-1 text-base">Serves {recipe.servings}</p>}

      <h3 className="mt-8 text-2xl">Ingredients</h3>
      <ul className="ruled mt-3">
        {recipe.ingredients.map((ing, i) => (
          <li key={i} className="flex flex-wrap items-baseline gap-x-3 py-[3px] leading-[26px]">
            {ing.quantity_is_vague || !ing.quantity ? (
              <span className="inline-block min-w-[4.5rem] border-2 border-ink bg-mirch px-2 text-center text-sm font-bold text-white" title={ing.heard_phrase ? `She said: ${ing.heard_phrase}` : undefined}>
                ? amount
              </span>
            ) : (
              <span className="min-w-[4.5rem] font-bold">{ing.quantity}</span>
            )}
            <span>{ing.name}</span>
            {ing.quantity_is_vague && ing.heard_phrase && <span className="font-display text-base text-mirch">{ing.heard_phrase}</span>}
            <Replay ts={ing.quantity_is_vague ? ing.timestamp : null} onReplay={onReplay} label={`Replay ${ing.name}`} />
          </li>
        ))}
      </ul>

      <h3 className="mt-10 text-2xl">Steps</h3>
      <ol className="mt-4 space-y-6">
        {recipe.steps.map((s) => (
          <li key={s.order} className="grid grid-cols-[2.5rem_1fr] gap-4">
            <span className="font-display grid h-10 w-10 place-items-center rounded-full border-[3px] border-ink bg-kesar text-xl">{s.order}</span>
            <div>
              <p className="text-xl leading-snug">
                {s.instruction}{" "}
                {s.heat && <span className="sticker align-middle">{s.heat} heat</span>}{" "}
                <Replay ts={s.timestamp} onReplay={onReplay} label={`Replay step ${s.order}`} />
              </p>
              {s.sensory_cue && (
                <p className="mt-2 flex gap-2 border-l-[6px] border-palak bg-palak/25 px-3 py-2 text-lg">
                  <Leaf className="mt-1 shrink-0" width={18} height={18} />
                  <span><span className="font-semibold">Look for: </span>{s.sensory_cue}</span>
                </p>
              )}
            </div>
          </li>
        ))}
      </ol>

      {recipe.cook_notes?.length > 0 && (
        <>
          <h3 className="mt-10 text-2xl">Her tips</h3>
          <ul className="mt-3 list-disc space-y-1 pl-6 text-lg">
            {recipe.cook_notes.map((n, i) => <li key={i}>{n}</li>)}
          </ul>
        </>
      )}
    </article>
  );
}
