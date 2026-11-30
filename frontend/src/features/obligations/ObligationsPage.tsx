import { useQuery } from "@tanstack/react-query";
import { getObligations } from "../../api/endpoints";
import { CitationDrawer } from "../../components/CitationDrawer";
import { Card } from "../../components/ui/Card";

export function ObligationsPage() {
  const query = useQuery({ queryKey: ["obligations"], queryFn: getObligations });

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">EXTRACTED REQUIREMENTS</div>
          <h1>Obligations</h1>
          <p>Every extracted requirement links to its originating clause and page.</p>
        </div>
      </div>
      {query.isError && <div className="notice error">{query.error.message}</div>}
      <div className="finding-list page-list">
        {query.data?.map((obligation) => (
          <Card key={obligation.id}>
            <div className="review-card-heading">
              <div>
                <div className="eyebrow">{obligation.responsible_party}</div>
                <h2>{obligation.summary}</h2>
              </div>
              {obligation.deadline && (
                <span className="badge badge-neutral">Due {obligation.deadline}</span>
              )}
            </div>
            <p className="gap-copy">{obligation.action_required}</p>
            <CitationDrawer citation={obligation.citation} />
          </Card>
        ))}
        {!query.data?.length && !query.isLoading && (
          <Card><div className="empty-state">No extracted obligations yet.</div></Card>
        )}
      </div>
    </div>
  );
}
