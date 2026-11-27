import { useQuery } from "@tanstack/react-query";
import { getAudit } from "../../api/endpoints";
import { AuditTimeline } from "../../components/AuditTimeline";
import { Card } from "../../components/ui/Card";

export function AuditPage() {
  const query = useQuery({ queryKey: ["audit"], queryFn: () => getAudit() });
  return (
    <div className="page">
      <div className="page-heading"><div><div className="eyebrow">APPEND-ONLY RECORD</div><h1>Audit trail</h1><p>Every officer decision, comment, and before/after state.</p></div></div>
      {query.isError && <div className="notice error">{query.error.message}</div>}
      <Card><AuditTimeline events={query.data ?? []} /></Card>
    </div>
  );
}

