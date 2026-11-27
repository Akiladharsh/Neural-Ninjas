const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}

export async function uploadPdf(file: File) {
  const data = new FormData();
  data.append("file", file);
  return request<{ document: { id: string; filename: string }; clauses_found: number }>("/ingest", {
    method: "POST",
    body: data
  });
}

