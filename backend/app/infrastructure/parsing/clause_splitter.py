import re
from collections import Counter


class ClauseSplitter:
    _clause_pattern = re.compile(
        r"(?m)^\s*((?:\d+(?:\.\d+)*(?:\([a-zA-Z0-9]+\))*" r"|\([a-zA-Z0-9]+\)|[a-zA-Z])[\).]?)\s+"
    )

    def split(self, pages: list[dict[str, str | int]]) -> list[dict[str, str | int]]:
        clauses: list[dict[str, str | int]] = []
        for page in pages:
            page_number = int(page["page_number"])
            text = str(page["text"])
            matches = list(self._clause_pattern.finditer(text))
            if not matches:
                if text.strip():
                    clauses.append(
                        {
                            "clause_reference": f"Page {page_number}",
                            "page_number": page_number,
                            "text": text.strip(),
                        }
                    )
                continue
            for index, match in enumerate(matches):
                end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
                clause_text = text[match.start() : end].strip()
                if clause_text:
                    clauses.append(
                        {
                            "clause_reference": match.group(1).rstrip("."),
                            "page_number": page_number,
                            "text": clause_text,
                        }
                    )
        reference_counts = Counter(str(clause["clause_reference"]) for clause in clauses)
        page_label_counts: Counter[str] = Counter()
        for clause in clauses:
            reference = str(clause["clause_reference"])
            if reference_counts[reference] > 1:
                page_number = int(clause["page_number"])
                page_label = f"Page {page_number}"
                page_label_counts[page_label] += 1
                occurrence = page_label_counts[page_label]
                clause["clause_reference"] = (
                    page_label if occurrence == 1 else f"{page_label} ({occurrence})"
                )
        return clauses
