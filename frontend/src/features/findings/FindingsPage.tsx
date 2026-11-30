import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";
import { getFindings } from "../../api/endpoints";
import { CitationDrawer } from "../../components/CitationDrawer";
import { ConfidenceBar } from "../../components/ConfidenceBar";
import { SeverityBadge } from "../../components/SeverityBadge";
import { Card } from "../../components/ui/Card";

export function FindingsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const status = searchParams.get("status") ?? "";
  const severity = searchParams.get("severity") ?? "";
  const query = useQuery({
    queryKey: ["findings", status, severity],
    queryFn: () => getFindings(status || undefined, severity || undefined)
  });

  const updateFilter = (key: "status" | "severity", value: string) => {
    const updated = new URLSearchParams(searchParams);
    if (value) updated.set(key, value);
    else updated.delete(key);
    setSearchParams(updated);
  };

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">CONTROL GAP REGISTER</div>
          <h1>Findings</h1>
          <p>Prioritized gaps, mapped controls, source citations, and confidence.</p>
        </div>
      </div>
      <div className="review-meta">
        <label>Status
          <select value={status} onChange={(event) => updateFilter("status", event.target.value)}>
            <option value="">All statuses</option>
            <option value="pending_review">Pending review</option>
            <option value="approved">Approved</option>
            <option value="edited">Edited</option>
            <option value="rejected">Rejected</option>
          </select>
        </label>
        <label>Severity
          <select value={severity} onChange={(event) => updateFilter("severity", event.target.value)}>
            <option value="">All severities</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </label>
      </div>
      {query.isError && <div className="notice error">{query.error.message}</div>}
      <div className="finding-list page-list">
        {query.data?.map((finding) => (
          <Card key={finding.id}>
            <div className="review-card-heading">
              <div>
                <div className="eyebrow">{finding.status.replace("_", " ")} · OWNER {finding.owner}</div>
                <h2>{finding.obligation.summary}</h2>
              </div>
              <SeverityBadge severity={finding.severity} />
            </div>
            <p className="gap-copy">{finding.gap_summary}</p>
            <div className="review-grid">
              <div><span className="stat-label">Mapped policy</span><strong>{finding.matched_policy ?? "No match"}</strong></div>
              <div><span className="stat-label">Mapped control</span><strong>{finding.matched_control ?? "No match"}</strong></div>
            </div>
            <ConfidenceBar value={finding.confidence} />
            <CitationDrawer citation={finding.obligation.citation} />
          </Card>
        ))}
        {!query.data?.length && !query.isLoading && (
          <Card><div className="empty-state">No findings match these filters.</div></Card>
        )}
      </div>
    </div>
  );
}
