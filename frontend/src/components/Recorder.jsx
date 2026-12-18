import { useEffect, useRef, useState } from "react";
import { Mic, Stop } from "./Icons.jsx";
import { fmtTime } from "../lib/format.js";

const MAX_SECONDS = 300;
const BARS = 36;

// Records from the microphone with MediaRecorder and hands back a File.
export default function Recorder({ onFile, disabled }) {
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [levels, setLevels] = useState(() => Array(BARS).fill(0.06));
  const [error, setError] = useState("");
  const r = useRef({});

  useEffect(() => () => cleanup(), []); // stop everything if the component unmounts

  function cleanup() {
    const s = r.current;
    clearInterval(s.timer);
    clearInterval(s.meter);
    s.stream?.getTracks().forEach((t) => t.stop());
    s.ctx?.close().catch(() => {});
    r.current = {};
  }

  async function start() {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setError("This browser can't record audio. Upload a file instead.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const type = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"].find((t) => MediaRecorder.isTypeSupported(t));
      const rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
      const chunks = [];
      rec.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      rec.onstop = () => {
        const mime = rec.mimeType || type || "audio/webm";
        const ext = mime.includes("mp4") ? "m4a" : mime.includes("ogg") ? "ogg" : "webm";
        onFile(new File([new Blob(chunks, { type: mime })], `recording.${ext}`, { type: mime }));
        cleanup();
        setRecording(false);
        setLevels(Array(BARS).fill(0.06));
      };

      // live level meter
      const ctx = new AudioContext();
      const analyser = ctx.createAnalyser();
      analyser.fftSize = 512;
      ctx.createMediaStreamSource(stream).connect(analyser);
      const buf = new Uint8Array(analyser.fftSize);
      const meter = setInterval(() => {
        analyser.getByteTimeDomainData(buf);
        let sum = 0;
        for (const v of buf) sum += ((v - 128) / 128) ** 2;
        const level = Math.min(1, Math.sqrt(sum / buf.length) * 4);
        setLevels((prev) => [...prev.slice(1), Math.max(0.06, level)]);
      }, 70);

      let elapsed = 0;
      const timer = setInterval(() => {
        elapsed += 1;
        setSeconds(elapsed);
        if (elapsed >= MAX_SECONDS) stop();
      }, 1000);

      r.current = { rec, stream, ctx, meter, timer };
      setSeconds(0);
      setRecording(true);
      rec.start();
    } catch (e) {
      cleanup();
      setError(
        e?.name === "NotAllowedError"
          ? "Microphone access is blocked. Allow it in your browser's address bar, or upload a file instead."
          : "Couldn't start the microphone. Upload a file instead."
      );
    }
  }

  function stop() {
    const rec = r.current.rec;
    if (rec && rec.state !== "inactive") rec.stop();
  }

  return (
    <div>
      <div className="flex h-20 items-center gap-[3px] border-[3px] border-ink bg-haldi px-3" aria-hidden="true">
        {levels.map((l, i) => (
          <span key={i} className={`w-full rounded-sm ${recording ? "bg-mirch" : "bg-ink/25"}`} style={{ height: `${Math.round(l * 100)}%`, transition: "height .07s linear" }} />
        ))}
      </div>
      <div className="mt-4 flex items-center gap-4">
        {recording ? (
          <button type="button" className="btn btn-red" onClick={stop}>
            <Stop /> Stop recording
          </button>
        ) : (
          <button type="button" className="btn btn-red" onClick={start} disabled={disabled}>
            <Mic /> Record now
          </button>
        )}
        <span className="font-display text-2xl tabular-nums" role="timer" aria-live="off">{fmtTime(seconds)}</span>
      </div>
      {error && <p role="alert" className="mt-3 font-semibold text-mirch">{error}</p>}
    </div>
  );
}
