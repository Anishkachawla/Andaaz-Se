const base = { width: 20, height: 20, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 2.4, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };

export const Play = (p) => (<svg {...base} {...p}><path d="M7 4.5v15l12-7.5z" fill="currentColor" /></svg>);
export const Check = (p) => (<svg {...base} {...p}><path d="M4 12.5l5 5L20 6.5" /></svg>);
export const Mic = (p) => (<svg {...base} {...p}><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0014 0M12 18v3" /></svg>);
export const Upload = (p) => (<svg {...base} {...p}><path d="M12 16V4M7 9l5-5 5 5M4 20h16" /></svg>);
export const Stop = (p) => (<svg {...base} {...p}><rect x="6" y="6" width="12" height="12" fill="currentColor" /></svg>);
export const Copy = (p) => (<svg {...base} {...p}><rect x="8" y="8" width="12" height="12" rx="1" /><path d="M16 8V4H4v12h4" /></svg>);
export const Printer = (p) => (<svg {...base} {...p}><path d="M7 9V3h10v6M7 17H4v-7h16v7h-3M7 14h10v7H7z" /></svg>);
export const Leaf = (p) => (<svg {...base} {...p}><path d="M5 19c0-9 5-14 15-14 0 10-5 15-14 15M5 19l8-8" /></svg>);
export const Arrow = (p) => (<svg {...base} {...p}><path d="M5 12h14M13 6l6 6-6 6" /></svg>);

export function Logo({ className = "" }) {
  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <svg width="34" height="34" viewBox="0 0 64 64" aria-hidden="true">
        <circle cx="32" cy="32" r="31" fill="#7D9C65" stroke="#2A2813" strokeWidth="3" />
        <path d="M10 26h44c0 18-10 28-22 28S10 44 10 26z" fill="#FFF2A0" stroke="#2A2813" strokeWidth="4" strokeLinejoin="round" />
        <path d="M15 34h34c-2 11-9 17-17 17s-15-6-17-17z" fill="#FF9C4C" />
      </svg>
      <span className="font-display text-2xl leading-none">
        Andaaz Se
      </span>
    </span>
  );
}
