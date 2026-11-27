export type FindingStatus = "pending_review" | "approved" | "edited" | "rejected";
export type Severity = "low" | "medium" | "high" | "critical";

export interface Citation {
  document_name: string;
  clause_reference: string;
  source_text: string;
  page_number: number | null;
}

export interface Obligation {
  id: string;
  source_document_id: string;
  summary: string;
  action_required: string;
  responsible_party: string;
  deadline: string | null;
  citation: Citation;
  confidence: number;
}

export interface Finding {
  id: string;
  obligation: Obligation;
  matched_policy: string | null;
  matched_control: string | null;
  gap_summary: string;
  severity: Severity;
  proposed_policy_text: string | null;
  original_policy_text: string | null;
  owner: string;
  confidence: number;
  status: FindingStatus;
  created_at: string;
}

export interface DashboardSummary {
  total_findings: number;
  by_status: Record<FindingStatus, number>;
  by_severity: Record<Severity, number>;
  upcoming_deadlines: { finding_id: string; summary: string; deadline: string; severity: Severity }[];
  open_obligations: Finding[];
}

export interface AuditEvent {
  id: string;
  entity_id: string;
  actor: string;
  action: string;
  comment: string | null;
  before_payload: Record<string, unknown> | null;
  after_payload: Record<string, unknown> | null;
  created_at: string;
}

