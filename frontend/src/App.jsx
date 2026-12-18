import { useEffect, useState } from "react";
import Landing from "./pages/Landing.jsx";
import Studio from "./pages/Studio.jsx";

// Tiny hash router, no library needed:
//   #/               landing page
//   #/studio         add a recording
//   #/studio/<id>    a job (progress or finished recipe). Refreshing the page resumes it.
//   #/sample         a ready-made sample recipe (works without the backend)
function useHash() {
  const [hash, setHash] = useState(window.location.hash || "#/");
  useEffect(() => {
    const onChange = () => {
      setHash(window.location.hash || "#/");
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);
  return hash;
}

export default function App() {
  const hash = useHash();
  const m = hash.match(/^#\/studio(?:\/([0-9a-f]{12}))?$/);

  if (hash === "#/sample") return <Studio key="sample" sample />;
  if (m) return <Studio key={m[1] || "new"} jobId={m[1] || null} />;
  return <Landing />;
}
