import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Activity, ArrowUpRight, FileUp, ShieldAlert } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getDashboard, runPipeline } from "../../api/endpoints";
import { uploadPdf } from "../../api/client";
import { SeverityBadge } from "../../components/SeverityBadge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export function DashboardPage() {
  const queryClient = useQueryClient();
  const [notice, setNotice] = useState("");
  const dashboard = useQuery({ queryKey: ["dashboard"], queryFn: getDashboard });
  const pipeline = useMutation({
    mutationFn: runPipeline,
    onSuccess: async (result) => {
      setNotice(`Processed ${result.documents_processed} document(s), creating ${result.findings_created} finding(s).`);
      await queryClient.invalidateQueries();
    },
    onError: (error) => setNotice(error.message)
  });
  const upload = useMutation({
    mutationFn: (file: File) => uploadPdf(file),
    onSuccess: (result) => setNotice(`Uploaded ${result.document.filename} · ${result.clauses_found} clause(s) found. Run analysis when ready.`),
    onError: (error) => setNotice(error.message)
  });
  const data = dashboard.data;
  const severityData = (["critical", "high", "medium", "low"] as const).map((severity) => ({
    severity,
    count: data?.by_severity[severity] ?? 0
  }));

  return (
    <div className="page">
      <div className="page-heading">
        <div><div className="eyebrow">OVERVIEW</div><h1>Compliance dashboard</h1><p>Regulatory changes translated into accountable, reviewable work.</p></div>
        <label className="button button-quiet upload-button">
          <FileUp size={16} /> Upload circular
          <input type="file" accept="application/pdf,.pdf" onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) upload.mutate(file);
            event.currentTarget.value = "";
          }} />
        </label>
      </div>
      {(notice || dashboard.isError) && <div className="notice" role="status">{notice || (dashboard.error as Error).message}</div>}
      <div className="stat-grid">
        <Card><span className="stat-label">Total findings</span><strong className="stat-number">{data?.total_findings ?? "—"}</strong><span className="stat-foot"><Activity size={14} /> Across ingested documents</span></Card>
        <Card><span className="stat-label">Awaiting review</span><strong className="stat-number">{data?.by_status.pending_review ?? "—"}</strong><span className="stat-foot">Needs a compliance decision</span></Card>
        <Card><span className="stat-label">High / critical</span><strong className="stat-number">{(data?.by_severity.high ?? 0) + (data?.by_severity.critical ?? 0)}</strong><span className="stat-foot"><ShieldAlert size={14} /> Prioritize these findings</span></Card>
      </div>
      <div className="dashboard-columns">
        <Card>
          <div className="section-title"><div><h2>Open obligations</h2><p>Source-cited items waiting for officer review.</p></div><Button onClick={() => pipeline.mutate()} disabled={pipeline.isPending}>{pipeline.isPending ? "Analyzing…" : "Run analysis"} <ArrowUpRight size={15} /></Button></div>
          {!data?.open_obligations.length && <div className="empty-state">Upload a PDF and run analysis, or load the demo dataset from the backend folder with <code>python -m scripts.seed_demo</code>.</div>}
          <div className="finding-list">
            {data?.open_obligations.slice(0, 6).map((finding) => (
              <article className="finding-row" key={finding.id}>
                <div className="finding-main"><div className="finding-title">{finding.obligation.summary}</div><span className="muted">{finding.owner} · {finding.matched_policy ? `Policy ${finding.matched_policy}` : "No policy match"}</span></div>
                <SeverityBadge severity={finding.severity} />
              </article>
            ))}
          </div>
        </Card>
        <Card>
          <div className="section-title"><div><h2>Upcoming deadlines</h2><p>Pending obligations due soon.</p></div></div>
          {!data?.upcoming_deadlines.length && <div className="empty-state">No upcoming deadlines recorded.</div>}
          {data?.upcoming_deadlines.map((deadline) => <div className="deadline" key={deadline.finding_id}><SeverityBadge severity={deadline.severity} /><div>{deadline.summary}<small>{deadline.deadline}</small></div></div>)}
          <div className="notice subtle">AI-generated interpretations and actions are drafts. Compliance officer sign-off is required.</div>
        </Card>
      </div>
      <Card>
        <div className="section-title">
          <div><h2>Findings by severity</h2><p>Use this distribution to prioritize officer review.</p></div>
        </div>
        <div style={{ width: "100%", height: 220 }}>
          <ResponsiveContainer>
            <BarChart data={severityData} margin={{ top: 8, right: 12, bottom: 8, left: 0 }}>
              <CartesianGrid stroke="#edf0ed" vertical={false} />
              <XAxis dataKey="severity" tickLine={false} axisLine={false} />
              <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
              <Tooltip />
              <Bar dataKey="count" fill="#176957" radius={[5, 5, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

