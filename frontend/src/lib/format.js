import sampleRecipe from "./sampleRecipe.json";
import sampleTranscript from "./sampleTranscript.json";

export function fmtTime(seconds) {
  const s = Math.max(0, Math.floor(seconds || 0));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function fmtSize(bytes) {
  return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

// Plain-text version of a recipe, for the Copy button.
export function recipeToText(recipe) {
  const lines = [recipe.title, "", recipe.summary, "", "Ingredients"];
  for (const i of recipe.ingredients) {
    lines.push(`- ${i.quantity || (i.quantity_is_vague ? "(amount not decided)" : "")} ${i.name}`.replace("-  ", "- "));
  }
  lines.push("", "Steps");
  for (const s of recipe.steps) {
    lines.push(`${s.order}. ${s.instruction}`);
    if (s.sensory_cue) lines.push(`   Look for: ${s.sensory_cue}`);
  }
  if (recipe.cook_notes?.length) lines.push("", "Notes", ...recipe.cook_notes.map((n) => `- ${n}`));
  return lines.join("\n");
}

// ---- Sample mode (no backend): bundled recipe + a pretend "resolve" that works in the browser ----
export const SAMPLE = { recipe: sampleRecipe, transcript: sampleTranscript };

export function applyAnswers(recipe, answers) {
  const out = structuredClone(recipe);
  for (const flag of out.ambiguities) {
    const answer = answers[flag.id];
    if (!answer) continue;
    flag.resolved_answer = answer;
    for (const ing of out.ingredients) {
      if (ing.heard_phrase === flag.heard_phrase) {
        ing.quantity = answer;
        ing.quantity_is_vague = false;
      }
    }
  }
  return out;
}
