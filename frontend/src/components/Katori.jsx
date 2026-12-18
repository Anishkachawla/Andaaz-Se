import { useEffect, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";

// The same words ("थोड़ा सा") can mean very different amounts. The bowl keeps refilling to show it.
const GUESSES = [
  { level: 0.16, label: "about 1 tbsp" },
  { level: 0.52, label: "about 1/2 cup" },
  { level: 0.82, label: "about 1 cup" },
];
const RIM = 118;
const BOTTOM = 255;
const yFor = (level) => BOTTOM - level * (BOTTOM - RIM);

export default function Katori() {
  const reduce = useReducedMotion();
  const [i, setI] = useState(1);

  useEffect(() => {
    if (reduce) return;
    const id = setInterval(() => setI((n) => (n + 1) % GUESSES.length), 2300);
    return () => clearInterval(id);
  }, [reduce]);

  const guess = GUESSES[i];

  return (
    <figure className="mx-auto w-full max-w-[420px]" aria-label="A bowl that fills to a different level each time, showing that 'thoda sa' has no fixed amount">
      <div className="relative grid aspect-square place-items-center">
      <div className="absolute inset-[2%] rounded-full border-[3px] border-ink bg-palak" />

      <svg viewBox="0 0 400 300" className="relative w-full" role="img" aria-hidden="true">
        <g transform="translate(40 0)">
        <defs>
          <clipPath id="bowl">
            <path d="M40 118 H280 C280 205 222 255 160 255 C98 255 40 205 40 118 Z" />
          </clipPath>
        </defs>

        {/* ruler */}
        {[
          [0.16, "1 tbsp"],
          [0.52, "1/2 cup"],
          [0.82, "1 cup"],
        ].map(([lv, text]) => (
          <g key={text}>
            <line x1="286" x2="302" y1={yFor(lv)} y2={yFor(lv)} stroke="#2A2813" strokeWidth="3" />
            <text x="306" y={yFor(lv) + 5} fontSize="15" fontWeight="600" fill="#2A2813" style={{ fontFamily: "Hind" }}>
              {text}
            </text>
          </g>
        ))}

        <path d="M40 118 H280 C280 205 222 255 160 255 C98 255 40 205 40 118 Z" fill="#FFF2A0" />
        <g clipPath="url(#bowl)">
          <motion.rect
            x="0"
            width="320"
            height="200"
            fill="#FF9C4C"
            initial={false}
            animate={{ y: yFor(guess.level) }}
            transition={reduce ? { duration: 0 } : { type: "spring", stiffness: 55, damping: 11 }}
          />
          <motion.ellipse
            cx="160"
            rx="125"
            ry="7"
            fill="#FFC48F"
            initial={false}
            animate={{ cy: yFor(guess.level) }}
            transition={reduce ? { duration: 0 } : { type: "spring", stiffness: 55, damping: 11 }}
          />
        </g>
        <path d="M40 118 H280 C280 205 222 255 160 255 C98 255 40 205 40 118 Z" fill="none" stroke="#2A2813" strokeWidth="6" strokeLinejoin="round" />
        <line x1="34" x2="286" y1="118" y2="118" stroke="#2A2813" strokeWidth="7" strokeLinecap="round" />
        <ellipse cx="160" cy="276" rx="52" ry="7" fill="#2A2813" opacity=".25" />
        </g>
      </svg>

      {/* what she said, and what we'd be guessing */}
      <div className="panel absolute left-0 top-[8%] rotate-[-3deg] px-4 py-3 sm:-left-6">
        <div className="font-display text-3xl leading-none">थोड़ा सा</div>
        <div className="mt-1 flex items-center gap-2 text-base" aria-live="off">
          <span aria-hidden="true">=</span>
          <AnimatePresence mode="wait">
            <motion.span
              key={guess.label}
              initial={reduce ? false : { y: 10, opacity: 0 }}
              animate={{ y: 0, opacity: 1 }}
              exit={reduce ? { opacity: 0 } : { y: -10, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="font-semibold text-mirch line-through decoration-2"
            >
              {guess.label}
            </motion.span>
          </AnimatePresence>
        </div>
      </div>

      <div className="absolute bottom-[3%] right-[7%] grid h-16 w-16 rotate-[8deg] place-items-center rounded-full border-[3px] border-ink bg-mirch font-display text-4xl text-white shadow-hard-sm animate-bob" aria-hidden="true">
        ?
      </div>
      </div>

      <figcaption className="mt-3 text-center text-lg font-medium">Same words. A different amount every time.</figcaption>
    </figure>
  );
}
