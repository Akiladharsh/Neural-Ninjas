export type FindingStatus = "pending_review" | "approved" | "edited" | "rejected";
export type Severity = "low" | "medium" | "high" | "critical";
export type BankApplicability =
  | "all"
  | "commercial_bank"
  | "cooperative_bank"
  | "small_finance_bank"
  | "payments_bank"
  | "insurer";

export interface Circular {
  id: string;
  filename: string;
  content_hash: string;
  uploaded_at: string;
  bank_applicability: BankApplicability;
  obligations_count: number;
  processed: boolean;
}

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
  owner_task: string | null;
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
  previous_hash: string;
  event_hash: string;
}

export interface AuditVerification {
  valid: boolean;
  events_checked: number;
  first_invalid_event_id: string | null;
}

export interface HealthStatus {
  status: string;
  mode: "llm" | "offline";
  counts: { documents: number; obligations: number; findings: number };
}

export interface RegulatoryQASource {
  source_id: string;
  document_id: string;
  document_name: string;
  clause_reference: string;
  page_number: number;
  excerpt: string;
}

export interface RegulatoryQAFinding {
  finding_id: string;
  summary: string;
  gap_summary: string;
  severity: Severity;
  owner: string;
  confidence: number;
  status: FindingStatus;
  matched_policy: string | null;
  matched_control: string | null;
  owner_task: string | null;
}

export interface RegulatoryQAResponse {
  answer: string;
  sources: RegulatoryQASource[];
  findings: RegulatoryQAFinding[];
}

