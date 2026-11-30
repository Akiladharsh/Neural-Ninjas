import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { askPolicyQuestion, askRegulatoryQuestion, getCirculars } from "../../api/endpoints";
import type { RegulatoryQAResponse } from "../../api/types";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

type QAMode = "policies" | "regulations";
type ChatMessage =
  | { role: "user"; text: string }
  | { role: "assistant"; response: RegulatoryQAResponse };

export function QAPage() {
  const [mode, setMode] = useState<QAMode>("policies");
  const [question, setQuestion] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const policyAnswer = useMutation({ mutationFn: askPolicyQuestion });
  const circulars = useQuery({ queryKey: ["circulars", "all"], queryFn: () => getCirculars() });
  const regulationAnswer = useMutation({
    mutationFn: ({ text, sourceId }: { text: string; sourceId: string }) =>
      askRegulatoryQuestion(text, sourceId || undefined),
    onSuccess: (response) => {
      setMessages((current) => [...current, { role: "assistant", response }]);
    }
  });

  function submitPolicyQuestion(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) return;
    policyAnswer.mutate(question.trim());
  }

  function submitRegulatoryQuestion(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = question.trim();
    if (!text || regulationAnswer.isPending) return;
    setMessages((current) => [...current, { role: "user", text }]);
    setQuestion("");
    regulationAnswer.mutate({ text, sourceId: documentId });
  }

  return (
    <div className="page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">{mode === "policies" ? "APPROVED POLICY ONLY" : "SOURCE-GROUNDED"}</div>
          <h1>{mode === "policies" ? "Employee Q&A" : "Regulatory document chat"}</h1>
          <p>
            {mode === "policies"
              ? "Answers quote approved handbook clauses or approved finding changes only."
              : "Gemini answers from retrieved clauses and findings, with citations. Offline mode returns matching source excerpts."}
          </p>
        </div>
      </div>

      <div className="action-row qa-mode-switch" role="tablist" aria-label="Q&A mode">
        <Button
          type="button"
          variant={mode === "policies" ? "primary" : "quiet"}
          role="tab"
          aria-selected={mode === "policies"}
          onClick={() => setMode("policies")}
        >
          Approved policy assistant
        </Button>
        <Button
          type="button"
          variant={mode === "regulations" ? "primary" : "quiet"}
          role="tab"
          aria-selected={mode === "regulations"}
          onClick={() => setMode("regulations")}
        >
          Uploaded regulation assistant
        </Button>
      </div>

      {mode === "policies" ? (
        <>
          <Card>
            <form onSubmit={submitPolicyQuestion}>
              <label className="edit-label">Ask a policy question
                <textarea value={question} onChange={(event) => setQuestion(event.target.value)} />
              </label>
              <Button disabled={!question.trim() || policyAnswer.isPending}>
                {policyAnswer.isPending ? "Searching approved policies…" : "Ask"}
              </Button>
            </form>
          </Card>
          {policyAnswer.isError && <div className="notice error">{policyAnswer.error.message}</div>}
          {policyAnswer.data && (
            <Card>
              <h2>Answer</h2>
              <p className="gap-copy">{policyAnswer.data.answer}</p>
              {policyAnswer.data.sources.map((source) => (
                <blockquote key={`${source.source}-${source.section_id}`}>
                  <strong>{source.source} · {source.title}</strong>
                  <p>{source.excerpt}</p>
                </blockquote>
              ))}
            </Card>
          )}
        </>
      ) : (
        <>
          {circulars.isError && <div className="notice error">{circulars.error.message}</div>}
          {regulationAnswer.isError && (
            <div className="notice error">{regulationAnswer.error.message}</div>
          )}
          <Card>
            <label className="edit-label">Search within
              <select value={documentId} onChange={(event) => setDocumentId(event.target.value)}>
                <option value="">All uploaded regulatory PDFs</option>
                {circulars.data?.map((circular) => (
                  <option key={circular.id} value={circular.id}>
                    {circular.filename} · {circular.id.slice(0, 8)}
                  </option>
                ))}
              </select>
            </label>
            <form onSubmit={submitRegulatoryQuestion}>
              <label className="edit-label">Ask about an obligation, clause, deadline, owner, or finding
                <textarea
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  placeholder="For example: What did we identify about customer-data retention?"
                />
              </label>
              <Button disabled={!question.trim() || regulationAnswer.isPending}>
                {regulationAnswer.isPending ? "Searching documents…" : "Ask about regulations"}
              </Button>
            </form>
          </Card>
          {!messages.length && (
            <Card>
              <p className="empty-state">
                Ask a question to search uploaded PDF clause text and any linked analysis. If the
                app finds no supporting source, it will say so rather than invent an answer.
              </p>
            </Card>
          )}
          <div className="qa-chat">
            {messages.map((message, index) => (
              <Card key={`${message.role}-${index}`} className={message.role === "user" ? "qa-user" : ""}>
                {message.role === "user" ? (
                  <>
                    <div className="eyebrow">YOU</div>
                    <p className="gap-copy">{message.text}</p>
                  </>
                ) : (
                  <>
                    <div className="eyebrow">REGULATORY COPILOT · SOURCE-BASED</div>
                    <p className="gap-copy">{message.response.answer}</p>
                    {message.response.sources.map((source) => (
                      <blockquote key={`${source.document_id}-${source.clause_reference}`}>
                        <strong>
                          [{source.source_id}] {source.document_name} · Page {source.page_number} · Clause {source.clause_reference}
                        </strong>
                        <p>{source.excerpt}</p>
                      </blockquote>
                    ))}
                    {message.response.findings.map((finding) => (
                      <div className="qa-finding" key={finding.finding_id}>
                        <strong>{finding.severity} · {finding.status.replaceAll("_", " ")}</strong>
                        <p>{finding.summary}</p>
                        <p>{finding.gap_summary}</p>
                        <small>
                          Owner: {finding.owner} · Confidence: {Math.round(finding.confidence * 100)}%
                          {finding.matched_policy ? ` · Policy ${finding.matched_policy}` : ""}
                          {finding.matched_control ? ` · Control ${finding.matched_control}` : ""}
                        </small>
                        {finding.owner_task && <p><strong>Draft task:</strong> {finding.owner_task}</p>}
                      </div>
                    ))}
                  </>
                )}
              </Card>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
