import { useRef } from "react";
import { motion, useReducedMotion, useScroll, useSpring } from "framer-motion";
import Katori from "../components/Katori.jsx";
import LiveDemo from "../components/LiveDemo.jsx";
import { Logo } from "../components/Icons.jsx";

const STEPS = [
  {
    title: "Record or upload",
    text: "Press record while she cooks, or upload a voice note or video you already have. Hindi and Hinglish both work.",
    tag: "mic or file",
  },
  {
    title: "It listens, then reads like a cook",
    text: "Whisper turns the audio into a timestamped transcript. An agent built with Strands pulls out ingredients and steps, and keeps every look-and-smell cue she gives.",
    tag: "Whisper + Strands agent",
  },
  {
    title: "You answer the flagged parts",
    text: "Each “thoda sa” comes back as one question with the exact moment to replay. Pick an amount, and the recipe is rewritten with it.",
    tag: "one tap each",
  },
];

const LEDGER = [
  { said: "एक चुटकी", gloss: "a pinch", result: "Understood", note: "Written as 1 pinch. No question needed.", tone: "bg-palak text-ink" },
  { said: "थोड़ा सा", gloss: "a little", result: "Asked", note: "Flagged with the moment to replay, so you decide the amount.", tone: "bg-mirch text-white" },
  { said: "जब रंग गहरा हो जाए", gloss: "when the colour deepens", result: "Kept", note: "Her words stay on the step as a look-for note.", tone: "bg-haldi text-ink" },
];

const BUILT_WITH = [
  { name: "Strands Agents", text: "AWS's open-source agent SDK. It runs the agent that reads the transcript." },
  { name: "Whisper", text: "Turns Hindi speech into text on your own computer." },
  { name: "Ollama", text: "Runs the language model locally, so nothing is sent to a paid API." },
];

function go(hash) {
  window.location.hash = hash;
}

export default function Landing() {
  const reduce = useReducedMotion();
  const stepsRef = useRef(null);
  const { scrollYProgress } = useScroll({ target: stepsRef, offset: ["start 75%", "end 60%"] });
  const line = useSpring(scrollYProgress, { stiffness: 80, damping: 20 });

  const rise = (delay) =>
    reduce
      ? {}
      : { initial: { y: 28, opacity: 0 }, animate: { y: 0, opacity: 1 }, transition: { delay, duration: 0.5, ease: "easeOut" } };

  return (
    <div>
      {/* ---------- hero ---------- */}
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <a href="#/" aria-label="Andaaz Se home"><Logo /></a>
        <nav className="flex items-center gap-3">
          <a href="#/sample" className="hidden font-semibold underline underline-offset-4 sm:inline">See a sample</a>
          <a href="#/studio" className="btn btn-red btn-sm">Make a recipe</a>
        </nav>
      </header>

      <section className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-20 pt-6 sm:px-6 lg:grid-cols-[1.3fr_1fr] lg:pt-14">
        <div>
          <motion.h1 className="text-[clamp(2.9rem,6.4vw,4.8rem)]" {...rise(0)}>
            Dadi never<br />wrote it down.
          </motion.h1>
          <motion.p className="mt-6 max-w-xl text-xl" {...rise(0.12)}>
            Record her cooking in Hindi or Hinglish. Andaaz Se turns it into a recipe a first-timer can follow, and asks you about every “thoda sa” instead of guessing.
          </motion.p>
          <motion.div className="mt-8 flex flex-wrap items-center gap-4" {...rise(0.24)}>
            <a href="#/studio" className="btn btn-red">Turn a recording into a recipe</a>
            <a href="#/sample" className="btn btn-haldi">See a sample recipe</a>
          </motion.div>
          <motion.p className="mt-5 text-base" {...rise(0.34)}>
            Runs on your own laptop. Your recordings stay with you.
          </motion.p>
        </div>
        <Katori />
      </section>

      {/* ---------- the hard part ---------- */}
      <section className="border-y-[3px] border-ink bg-palak">
        <div className="mx-auto grid max-w-6xl gap-10 px-4 py-20 sm:px-6 lg:grid-cols-[1fr_1.1fr] lg:items-center">
          <div>
            <h2 className="text-4xl sm:text-5xl">A microphone can't hear a hand gesture.</h2>
            <p className="mt-5 max-w-lg text-xl">
              When dadi says “itna sa”, she shows the amount with her hand. The audio only has the words. So we don't make up a number. We mark the moment and ask you.
            </p>
            <p className="mt-4 max-w-lg text-xl">Try it on the right: pick what she showed.</p>
          </div>
          <LiveDemo />
        </div>
      </section>

      {/* ---------- how it works ---------- */}
      <section className="mx-auto max-w-6xl px-4 py-24 sm:px-6">
        <h2 className="text-4xl sm:text-5xl">From a voice note to a recipe</h2>
        <ol ref={stepsRef} className="relative mt-12 max-w-3xl">
          <span className="absolute bottom-6 left-[27px] top-6 w-[3px] bg-ink/20" aria-hidden="true" />
          <motion.span className="absolute bottom-6 left-[27px] top-6 w-[3px] origin-top bg-mirch" style={{ scaleY: reduce ? 1 : line }} aria-hidden="true" />
          {STEPS.map((s, i) => (
            <li key={s.title} className="relative grid grid-cols-[56px_1fr] gap-5 pb-12 last:pb-0">
              <span className="font-display relative z-10 grid h-14 w-14 place-items-center rounded-full border-[3px] border-ink bg-kesar text-2xl">{i + 1}</span>
              <div>
                <h3 className="text-2xl sm:text-3xl">{s.title}</h3>
                <p className="mt-2 max-w-xl">{s.text}</p>
                <span className="sticker mt-3">{s.tag}</span>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* ---------- what you get ---------- */}
      <section className="border-y-[3px] border-ink bg-kesar">
        <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6">
          <h2 className="text-4xl sm:text-5xl">What she says, and what you get</h2>
          <ul className="mt-10 border-t-[3px] border-ink">
            {LEDGER.map((r) => (
              <li key={r.said} className="grid items-center gap-3 border-b-[3px] border-dashed border-ink py-6 md:grid-cols-[1.2fr_1.6fr_9.5rem] md:gap-8">
                <div>
                  <p className="font-display text-3xl sm:text-4xl">{r.said}</p>
                  <p className="text-base">{r.gloss}</p>
                </div>
                <p className="max-w-md text-lg">{r.note}</p>
                <span className={`justify-self-start border-[3px] border-ink px-4 py-1 text-center text-lg font-bold md:w-full ${r.tone}`}>{r.result}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* ---------- built with ---------- */}
      <section className="mx-auto max-w-6xl px-4 py-24 sm:px-6">
        <h2 className="max-w-2xl text-4xl sm:text-5xl">Open source, on your machine</h2>
        <p className="mt-4 max-w-2xl text-xl">No account, no bill. The whole pipeline runs on your laptop.</p>
        <dl className="mt-10 grid gap-6 md:grid-cols-3">
          {BUILT_WITH.map((b, i) => (
            <div key={b.name} className={`panel p-6 ${i === 1 ? "md:translate-y-4" : ""}`}>
              <dt className="font-display text-2xl">{b.name}</dt>
              <dd className="mt-2">{b.text}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* ---------- final call ---------- */}
      <section className="border-t-[3px] border-ink bg-mirch text-haldi">
        <div className="mx-auto flex max-w-6xl flex-col items-start gap-8 px-4 py-20 sm:px-6 md:flex-row md:items-center md:justify-between">
          <h2 className="max-w-2xl text-4xl sm:text-5xl">Save the recipe before it's only in someone's head.</h2>
          <button type="button" className="btn btn-haldi shrink-0" onClick={() => go("#/studio")}>Make a recipe</button>
        </div>
      </section>

      <footer className="px-4 py-8 text-center text-base sm:px-6">
        Built for Winter Hacks with Strands Agents, Whisper and Ollama.
      </footer>
    </div>
  );
}
