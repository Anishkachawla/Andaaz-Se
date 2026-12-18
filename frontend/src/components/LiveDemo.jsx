import { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Check } from "./Icons.jsx";

const OPTIONS = ["1/2 cup", "1 cup", "1.5 cups"];

// A tiny working version of the app's core idea: pick the amount dadi showed with her hand.
export default function LiveDemo() {
  const reduce = useReducedMotion();
  const [choice, setChoice] = useState(null);

  return (
    <div className="panel ruled p-5 sm:p-7">
      <p className="text-sm font-semibold">What the microphone heard, at 0:44</p>
      <p className="font-display mt-1 text-2xl leading-snug sm:text-3xl">
        दूध अंदाज़ से डालो, करीब <span className="wavy">इतना सा</span>
      </p>

      <hr className="my-5 border-t-[3px] border-dashed border-ink" />

      <p className="text-sm font-semibold">The recipe step</p>
      <p className="mt-1 text-xl leading-snug">
        Pour in{" "}
        <AnimatePresence mode="wait" initial={false}>
          {choice ? (
            <motion.span
              key={choice}
              initial={reduce ? false : { scale: 0.8, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              className="inline-flex items-center gap-1 border-2 border-ink bg-palak px-2 font-semibold"
            >
              <Check width={16} height={16} /> {choice}
            </motion.span>
          ) : (
            <motion.span
              key="q"
              exit={reduce ? undefined : { scale: 0.8, opacity: 0 }}
              className="inline-block border-2 border-ink bg-mirch px-2 font-semibold text-white"
            >
              ? how much
            </motion.span>
          )}
        </AnimatePresence>{" "}
        of milk once the carrots turn a deeper colour.
      </p>

      <div className="mt-6">
        <p className="font-semibold">She showed the amount with her hand. What did you see?</p>
        <div className="mt-3 flex flex-wrap gap-2" role="group" aria-label="Pick the amount of milk">
          {OPTIONS.map((o) => (
            <button key={o} type="button" className="chip" aria-pressed={choice === o} onClick={() => setChoice(o)}>
              {o}
            </button>
          ))}
          {choice && (
            <button type="button" className="px-2 font-semibold underline underline-offset-4" onClick={() => setChoice(null)}>
              Reset
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
