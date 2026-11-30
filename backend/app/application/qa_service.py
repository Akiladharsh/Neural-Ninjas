import re
from pathlib import Path
from typing import ClassVar

from app.domain.ports.repositories import PublishedPolicyRepository
from app.infrastructure.parsing.policy_loader import load_policy_sections


class PolicyQAService:
    _stop_words: ClassVar[set[str]] = {
        "the",
        "what",
        "how",
        "should",
        "can",
        "does",
        "are",
        "for",
        "and",
        "with",
    }

    def __init__(
        self,
        handbook_path: Path,
        published_policies: PublishedPolicyRepository,
    ) -> None:
        self._handbook_path = handbook_path
        self._published_policies = published_policies

    def answer(self, question: str) -> dict[str, object]:
        question_terms = {
            term
            for term in re.findall(r"[a-z0-9]{3,}", question.casefold())
            if term not in self._stop_words
        }
        candidates: list[tuple[str, str, str, str]] = [
            (section_id, title, text, f"Handbook {section_id}")
            for section_id, title, text in load_policy_sections(self._handbook_path)
            if text
        ]
        candidates.extend(
            (
                item["policy_section_id"],
                f"Approved finding {item['finding_id'][:8]}",
                item["clause_text"],
                f"Approved finding {item['finding_id']}",
            )
            for item in self._published_policies.list_approved()
        )
        ranked = sorted(
            (
                (
                    len(
                        question_terms
                        & {
                            term
                            for term in re.findall(r"[a-z0-9]{3,}", f"{title} {text}".casefold())
                            if term not in self._stop_words
                        }
                    ),
                    section_id,
                    title,
                    text,
                    source,
                )
                for section_id, title, text, source in candidates
            ),
            reverse=True,
        )
        if not ranked or ranked[0][0] == 0:
            return {
                "answer": (
                    "The approved policy material does not answer this question. "
                    "Please ask Compliance for guidance."
                ),
                "sources": [],
            }
        _, section_id, title, text, source = ranked[0]
        return {
            "answer": (
                f"Approved policy material in {source} states: {text.strip()} "
                "Confirm applicability with Compliance before acting."
            ),
            "sources": [
                {
                    "section_id": section_id,
                    "title": title,
                    "source": source,
                    "excerpt": text.strip(),
                }
            ],
        }
