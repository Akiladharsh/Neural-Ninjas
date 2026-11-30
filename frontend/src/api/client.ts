const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(body?.detail ?? `Request failed (${response.status})`);
  }
  return (await response.json()) as T;
}

export async function uploadPdf(file: File, bankApplicability = "all") {
  const data = new FormData();
  data.append("file", file);
  data.append("bank_applicability", bankApplicability);
  return request<{ document: { id: string; filename: string }; clauses_found: number }>("/ingest/upload", {
    method: "POST",
    body: data
  });
}

