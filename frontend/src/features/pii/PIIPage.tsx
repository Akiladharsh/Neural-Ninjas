import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { scanPII } from "../../api/endpoints";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

type ScanValue = string | number | boolean | null;
type ScanRecord = Record<string, ScanValue>;

function parseRecords(source: string): ScanRecord[] {
  const parsed: unknown = JSON.parse(source);
  if (!Array.isArray(parsed)) throw new Error("Enter a JSON array of flat records.");
  return parsed.map((item, index) => {
    if (typeof item !== "object" || item === null || Array.isArray(item)) {
      throw new Error(`Record ${index + 1} must be a JSON object.`);
    }
    const record: ScanRecord = {};
    for (const [key, value] of Object.entries(item)) {
      if (
        typeof value !== "string" &&
        typeof value !== "number" &&
        typeof value !== "boolean" &&
        value !== null
      ) {
        throw new Error(`Field "${key}" in record ${index + 1} must be a scalar value.`);
      }
      record[key] = value;
    }
    return record;
  });
}

export function PIIPage() {
  const [source, setSource] = useState('[{"email":"person@example.com","phone":"9876543210"}]');
  const [parseError, setParseError] = useState("");
  const scan = useMutation({ mutationFn: scanPII });

  const submit = () => {
    try {
      setParseError("");
      scan.mutate(parseRecords(source));
    } catch (error) {
      setParseError(error instanceof Error ? error.message : "Invalid JSON input.");
    }
  };
  const errorMessage =
    parseError || (scan.error instanceof Error ? scan.error.message : "The scan failed.");

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">LOCAL DEMO SCAN</div>
          <h1>Personal-data scan</h1>
          <p>Sample records are scanned in memory; raw values are not returned or stored.</p>
        </div>
      </div>
      <Card>
        <label className="edit-label">Sample JSON records
          <textarea value={source} onChange={(event) => setSource(event.target.value)} />
        </label>
        <Button onClick={submit} disabled={scan.isPending}>{scan.isPending ? "Scanning…" : "Scan sample"}</Button>
      </Card>
      {(parseError || scan.isError) && (
        <div className="notice error">{errorMessage}</div>
      )}
      {scan.data && (
        <Card>
          <h2>{scan.data.total_findings} sensitive field(s) found</h2>
          {!scan.data.findings.length && <p className="gap-copy">No matches found.</p>}
          {scan.data.findings.map((finding) => (
            <div className="finding-row" key={`${finding.record_index}-${finding.field_name}`}>
              <span>Record {finding.record_index + 1} · {finding.field_name}</span>
              <span className="badge badge-high">{finding.sensitivity_types.join(", ")}</span>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
