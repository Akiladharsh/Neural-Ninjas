import { useState } from "react";
import type { Citation } from "../api/types";
import { Button } from "./ui/Button";

export function CitationDrawer({ citation }: { citation: Citation }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="citation">
      <Button variant="quiet" onClick={() => setOpen(!open)}>
        {open ? "Hide source clause" : `View source · Clause ${citation.clause_reference}`}
      </Button>
      {open && (
        <blockquote>
          <strong>{citation.document_name}{citation.page_number ? ` · p. ${citation.page_number}` : ""}</strong>
          <p>{citation.source_text}</p>
        </blockquote>
      )}
    </div>
  );
}

