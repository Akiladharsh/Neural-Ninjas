import { useQuery } from "@tanstack/react-query";
import { getFindings } from "../../api/endpoints";
import { CitationDrawer } from "../../components/CitationDrawer";
import { ConfidenceBar } from "../../components/ConfidenceBar";
import { SeverityBadge } from "../../components/SeverityBadge";
import { Card } from "../../components/ui/Card";

export function ObligationsPage() {
  const query = useQuery({ queryKey: ["findings"], queryFn: () => getFindings() });
  return (
    <div className="page">
      <div className="page-heading"><div><div className="eyebrow">REGULATORY REGISTER</div><h1>Findings & obligations</h1><p>Trace every identified gap back to its source clause.</p></div></div>
      {query.isError && <div className="notice error">{query.error.message}</div>}
      <div className="finding-list page-list">
        {query.data?.map((item) => <Card key={item.id}>
          <div className="review-card-heading"><div><div className="eyebrow">{item.status.replace("_", " ")} · OWNER {item.owner}</div><h2>{item.obligation.summary}</h2></div><SeverityBadge severity={item.severity} /></div>
          <p className="gap-copy">{item.gap_summary}</p><ConfidenceBar value={item.confidence} /><CitationDrawer citation={item.obligation.citation} />
        </Card>)}
        {!query.data?.length && !query.isLoading && <Card><div className="empty-state">No obligations yet. Upload a PDF or seed the demo.</div></Card>}
      </div>
    </div>
  );
}

