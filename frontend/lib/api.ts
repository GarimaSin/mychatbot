import type { ChatResponse, DocumentItem } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function sendChatMessage(input: {
  message: string;
  session_id?: string;
  customer_email?: string;
}): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE}/api/v1/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(input)
  });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function sendFeedback(messageId: string, rating: 1 | -1): Promise<void> {
  const res = await fetch(`${API_BASE}/api/v1/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message_id: messageId, rating })
  });
  if (!res.ok) throw new Error(await readError(res));
}

export async function listDocuments(adminKey: string): Promise<DocumentItem[]> {
  const res = await fetch(`${API_BASE}/api/v1/documents`, {
    headers: { "x-admin-api-key": adminKey }
  });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

export async function uploadDocument(adminKey: string, file: File, title: string): Promise<DocumentItem> {
  const form = new FormData();
  form.append("file", file);
  if (title) form.append("title", title);

  const res = await fetch(`${API_BASE}/api/v1/documents`, {
    method: "POST",
    headers: { "x-admin-api-key": adminKey },
    body: form
  });
  if (!res.ok) throw new Error(await readError(res));
  return res.json();
}

async function readError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    return data.detail || data.message || `Request failed with ${res.status}`;
  } catch {
    return `Request failed with ${res.status}`;
  }
}
