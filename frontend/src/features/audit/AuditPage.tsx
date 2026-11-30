import { useMutation, useQuery } from "@tanstack/react-query";
import { getAudit, verifyAuditChain } from "../../api/endpoints";
import { AuditTimeline } from "../../components/AuditTimeline";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export function AuditPage() {
  const query = useQuery({ queryKey: ["audit"], queryFn: () => getAudit() });
  const verification = useMutation({ mutationFn: verifyAuditChain });
  return (
    <div className="page">
      <div className="page-heading">
        <div><div className="eyebrow">TAMPER-EVIDENT RECORD</div><h1>Audit trail</h1><p>Officer decisions linked by a verifiable hash chain.</p></div>
        <Button onClick={() => verification.mutate()} disabled={verification.isPending}>
          {verification.isPending ? "Verifying…" : "Verify audit chain"}
        </Button>
      </div>
      {query.isError && <div className="notice error">{query.error.message}</div>}
      {verification.isError && <div className="notice error">{verification.error.message}</div>}
      {verification.data && (
        <div className={`notice ${verification.data.valid ? "" : "error"}`} role="status">
          {verification.data.valid
            ? `Chain integrity verified (${verification.data.events_checked} event(s)).`
            : `Audit chain integrity check failed at event ${verification.data.first_invalid_event_id}.`}
        </div>
      )}
      <Card><AuditTimeline events={query.data ?? []} /></Card>
    </div>
  );
}

