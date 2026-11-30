import { request } from "./client";
import type {
  AuditEvent,
  AuditVerification,
  Circular,
  DashboardSummary,
  Finding,
  HealthStatus,
  Obligation,
  RegulatoryQAResponse
} from "./types";

export const getHealth = () => request<HealthStatus>("/health");
export const getDashboard = () => request<DashboardSummary>("/dashboard/summary");
export const getCirculars = (bankApplicability?: string) =>
  request<Circular[]>(
    `/circulars${bankApplicability ? `?bank_applicability=${bankApplicability}` : ""}`
  );
export const getObligations = () => request<Obligation[]>("/obligations");
export const getFindings = (status?: string, severity?: string) => {
  const query = new URLSearchParams();
  if (status) query.set("status", status);
  if (severity) query.set("severity", severity);
  return request<Finding[]>(`/findings${query.size ? `?${query}` : ""}`);
};
export const getAudit = (entityId?: string) =>
  request<AuditEvent[]>(`/audit${entityId ? `?entity_id=${encodeURIComponent(entityId)}` : ""}`);
export const verifyAuditChain = () => request<AuditVerification>("/audit/verify");
export const runPipeline = (documentId?: string) =>
  request<{ documents_processed: number; findings_created: number }>(
    `/pipeline/run${documentId ? `?document_id=${encodeURIComponent(documentId)}` : ""}`,
    {
    method: "POST"
    }
  );

export const askPolicyQuestion = (question: string) =>
  request<{ answer: string; sources: { section_id: string; title: string; source: string; excerpt: string }[] }>("/qa", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question })
  });

export const askRegulatoryQuestion = (question: string, documentId?: string) =>
  request<RegulatoryQAResponse>("/qa/regulations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, document_id: documentId || null })
  });

export const scanPII = (records: Record<string, string | number | boolean | null>[]) =>
  request<{ findings: { record_index: number; field_name: string; sensitivity_types: string[] }[]; total_findings: number }>("/pii/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ records })
  });
export const reviewFinding = (
  id: string,
  action: "approve" | "edit" | "reject",
  comment: string,
  actor: string,
  edited_payload?: Record<string, string>
) =>
  request<Finding>(`/findings/${id}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action, comment, actor, edited_payload })
  });

