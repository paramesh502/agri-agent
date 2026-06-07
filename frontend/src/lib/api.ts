const BASE = "/api/v1";

export async function sendMessage(sessionId: string, message: string) {
  const res = await fetch(`${BASE}/chat/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body?.detail || res.statusText;
    throw new Error(`${res.status}: ${detail}`);
  }
  return res.json();
}

export async function getChatHistory(sessionId: string) {
  const res = await fetch(`${BASE}/chat/history/${sessionId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function analyzeImage(file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/vision/analyze`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Analysis failed");
  }
  return res.json();
}

export async function getFarmerProfile(sessionId: string) {
  const res = await fetch(`${BASE}/farmer/profile/${sessionId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function updateFarmerProfile(data: {
  session_id: string;
  name?: string;
  location?: string;
  state?: string;
}) {
  const res = await fetch(`${BASE}/farmer/profile`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
