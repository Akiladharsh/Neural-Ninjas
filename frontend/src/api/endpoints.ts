import { request } from "./client";
import type { AuditEvent, DashboardSummary, Finding } from "./types";

export const getDashboard = () => request<DashboardSummary>("/dashboard/summary");
export const getFindings = (status?: string) =>
  request<Finding[]>(`/findings${status ? `?status=${status}` : ""}`);
export const getAudit = (entityId?: string) =>
  request<AuditEvent[]>(`/audit${entityId ? `?entity_id=${encodeURIComponent(entityId)}` : ""}`);
export const runPipeline = () =>
  request<{ documents_processed: number; findings_created: number }>("/pipeline/run", {
    method: "POST"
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

