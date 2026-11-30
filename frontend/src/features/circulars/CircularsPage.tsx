import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileUp, Play } from "lucide-react";
import { useSearchParams } from "react-router";
import { uploadPdf } from "../../api/client";
import { getCirculars, runPipeline } from "../../api/endpoints";
import type { BankApplicability } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

const applicabilityOptions: { value: BankApplicability; label: string }[] = [
  { value: "all", label: "All regulated entities" },
  { value: "commercial_bank", label: "Commercial bank" },
  { value: "cooperative_bank", label: "Cooperative bank" },
  { value: "small_finance_bank", label: "Small finance bank" },
  { value: "payments_bank", label: "Payments bank" },
  { value: "insurer", label: "Insurer" }
];

export function CircularsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [notice, setNotice] = useState("");
  const applicability = (searchParams.get("bank_applicability") ?? "all") as BankApplicability;
  const queryClient = useQueryClient();
  const circulars = useQuery({
    queryKey: ["circulars", applicability],
    queryFn: () => getCirculars(applicability)
  });
  const upload = useMutation({
    mutationFn: (file: File) => uploadPdf(file, applicability),
    onSuccess: async (result) => {
      setNotice(`Uploaded ${result.document.filename}; ${result.clauses_found} clause(s) found.`);
      await queryClient.invalidateQueries({ queryKey: ["circulars"] });
    },
    onError: (error) => setNotice(error.message)
  });
  const pipeline = useMutation({
    mutationFn: (documentId?: string) => runPipeline(documentId),
    onSuccess: async (result) => {
      setNotice(
        `Analyzed ${result.documents_processed} document(s) and created ${result.findings_created} finding(s).`
      );
      await queryClient.invalidateQueries();
    },
    onError: (error) => setNotice(error.message)
  });

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">REGULATORY INTAKE</div>
          <h1>Circulars</h1>
          <p>Upload PDFs and analyze one circular at a time, or run all unprocessed documents.</p>
        </div>
        <div className="action-row">
          <label className="button button-quiet upload-button">
            <FileUp size={16} /> Upload PDF
            <input
              type="file"
              accept="application/pdf,.pdf"
              onChange={(event) => {
                const file = event.currentTarget.files?.[0];
                if (file) upload.mutate(file);
                event.currentTarget.value = "";
              }}
            />
          </label>
          <Button onClick={() => pipeline.mutate(undefined)} disabled={pipeline.isPending}>
            <Play size={15} /> {pipeline.isPending ? "Analyzing…" : "Run all unprocessed"}
          </Button>
        </div>
      </div>
      {notice && <div className="notice" role="status">{notice}</div>}
      {circulars.isError && <div className="notice error">{circulars.error.message}</div>}
      <Card>
        <label className="stat-label" htmlFor="applicability-filter">Filter by regulated entity</label>
        <select
          id="applicability-filter"
          value={applicability}
          onChange={(event) => setSearchParams({ bank_applicability: event.target.value })}
        >
          {applicabilityOptions.map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
      </Card>
      <div className="finding-list page-list" style={{ marginTop: 16 }}>
        {circulars.data?.map((circular) => (
          <Card key={circular.id}>
            <div className="review-card-heading">
              <div>
                <div className="eyebrow">{circular.bank_applicability.replaceAll("_", " ")}</div>
                <h2>{circular.filename}</h2>
              </div>
              <div className="circular-actions">
                <span className="badge badge-neutral">
                  {circular.processed ? `${circular.obligations_count} obligation(s)` : "Not analyzed"}
                </span>
                {!circular.processed && (
                  <Button
                    variant="quiet"
                    disabled={pipeline.isPending}
                    onClick={() => pipeline.mutate(circular.id)}
                  >
                    {pipeline.isPending && pipeline.variables === circular.id
                      ? "Analyzing…"
                      : "Analyze this PDF"}
                  </Button>
                )}
              </div>
            </div>
            <p className="muted">
              Uploaded {new Date(circular.uploaded_at).toLocaleString()} · SHA-256 {circular.content_hash.slice(0, 12)}
            </p>
          </Card>
        ))}
        {!circulars.data?.length && !circulars.isLoading && (
          <Card><div className="empty-state">No circulars for this applicability filter. Upload a PDF to start.</div></Card>
        )}
      </div>
    </div>
  );
}
