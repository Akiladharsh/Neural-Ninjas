import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getFindings, reviewFinding } from "../../api/endpoints";
import { ConfidenceBar } from "../../components/ConfidenceBar";
import { DiffView } from "../../components/DiffView";
import { SeverityBadge } from "../../components/SeverityBadge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export function ReviewPage() {
  const client = useQueryClient();
  const [comment, setComment] = useState("");
  const [actor, setActor] = useState("Compliance Officer");
  const [edits, setEdits] = useState<Record<string, string>>({});
  const findings = useQuery({ queryKey: ["findings", "pending_review"], queryFn: () => getFindings("pending_review") });
  const review = useMutation({
    mutationFn: ({ id, action, edited }: { id: string; action: "approve" | "edit" | "reject"; edited?: Record<string, string> }) =>
      reviewFinding(id, action, comment, actor, edited),
    onSuccess: async () => {
      setComment("");
      await client.invalidateQueries();
    }
  });

  return (
    <div className="page">
      <div className="page-heading"><div><div className="eyebrow">HUMAN-IN-THE-LOOP</div><h1>Officer review</h1><p>Review the source, assess the proposed action, and record your decision.</p></div></div>
      <div className="review-meta"><label>Reviewer<input value={actor} onChange={(event) => setActor(event.target.value)} /></label><label>Decision comment<input value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Required for every decision" /></label></div>
      {review.isError && <div className="notice error">{review.error.message}</div>}
      {findings.isError && <div className="notice error">{findings.error.message}</div>}
      {!findings.data?.length && <Card><div className="empty-state">No findings are awaiting review.</div></Card>}
      <div className="review-list">
        {findings.data?.map((finding) => (
          <Card key={finding.id}>
            <div className="review-card-heading"><div><div className="eyebrow">FINDING · {finding.id.slice(0, 8)}</div><h2>{finding.obligation.summary}</h2></div><SeverityBadge severity={finding.severity} /></div>
            <div className="review-workspace">
              <section className="review-panel">
                <h3>Regulatory source</h3>
                <div className="stat-label">{finding.obligation.citation.document_name} · Page {finding.obligation.citation.page_number ?? "—"} · Clause {finding.obligation.citation.clause_reference}</div>
                <blockquote><p>{finding.obligation.citation.source_text}</p></blockquote>
              </section>
              <section className="review-panel">
                <h3>AI finding</h3>
                <p className="gap-copy">{finding.gap_summary}</p>
                <div className="review-grid"><div><span className="stat-label">Owner</span><strong>{finding.owner}</strong></div><div><span className="stat-label">Coverage</span><strong>{finding.matched_policy ? `Policy ${finding.matched_policy}` : "No policy"} · {finding.matched_control ?? "No control"}</strong></div></div>
                <ConfidenceBar value={finding.confidence} />
              </section>
              <section className="review-panel">
                <h3>Proposed fix</h3>
                <DiffView original={finding.original_policy_text} proposed={finding.proposed_policy_text} className="review-diff" />
                {finding.owner_task && <p className="gap-copy"><strong>Draft owner task:</strong> {finding.owner_task}</p>}
              </section>
            </div>
            <label className="edit-label">Edit proposed action (optional before saving an edit)
              <textarea value={edits[finding.id] ?? finding.proposed_policy_text ?? ""} onChange={(event) => setEdits({ ...edits, [finding.id]: event.target.value })} />
            </label>
            <div className="action-row">
              <Button variant="quiet" disabled={!comment.trim() || !actor.trim() || review.isPending} onClick={() => review.mutate({ id: finding.id, action: "reject" })}>Reject</Button>
              <Button variant="quiet" disabled={!comment.trim() || !actor.trim() || review.isPending} onClick={() => review.mutate({ id: finding.id, action: "edit", edited: { proposed_policy_text: edits[finding.id] ?? finding.proposed_policy_text ?? "" } })}>Save edit</Button>
              <Button disabled={!comment.trim() || !actor.trim() || review.isPending} onClick={() => review.mutate({ id: finding.id, action: "approve" })}>Approve</Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

