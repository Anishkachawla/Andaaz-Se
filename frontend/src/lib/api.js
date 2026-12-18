// Talks to the FastAPI backend. In dev, Vite proxies /api to :8000 (see vite.config.js).
const BASE = "/api";

async function request(path, options) {
  let res;
  try {
    res = await fetch(BASE + path, options);
  } catch {
    const err = new Error("Can't reach the server. Is the backend running on port 8000?");
    err.status = 0;
    throw err;
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* not JSON */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export function createJob(file) {
  const form = new FormData();
  form.append("file", file, file.name);
  return request("/jobs", { method: "POST", body: form });
}

export const createSampleJob = () => request("/jobs/sample", { method: "POST" });
export const getJob = (id) => request(`/jobs/${id}`);
export const retryJob = (id) => request(`/jobs/${id}/retry`, { method: "POST" });

export function resolveJob(id, answers) {
  return request(`/jobs/${id}/resolve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(answers),
  });
}

export const audioUrl = (id) => `${BASE}/jobs/${id}/audio`;
