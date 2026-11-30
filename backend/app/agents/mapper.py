import re
from pathlib import Path
from typing import ClassVar

from app.core.constants import MAPPING_SEARCH_LIMIT, MIN_POLICY_MATCH_SIMILARITY
from app.domain.models.obligation import Obligation
from app.domain.ports.vector_store import VectorStore
from app.infrastructure.parsing.excel_loader import ExcelControlLoader
from app.infrastructure.parsing.policy_loader import load_policy_sections


class ObligationMapperAgent:
    _generic_match_terms: ClassVar[set[str]] = {
        "a",
        "an",
        "and",
        "are",
        "available",
        "by",
        "compliance",
        "control",
        "controls",
        "entity",
        "evidence",
        "for",
        "function",
        "in",
        "is",
        "it",
        "make",
        "may",
        "must",
        "of",
        "on",
        "or",
        "owner",
        "owners",
        "regulated",
        "retain",
        "review",
        "shall",
        "should",
        "the",
        "to",
        "with",
    }

    def __init__(
        self,
        handbook_path: Path,
        control_path: Path,
        vector_store: VectorStore,
    ) -> None:
        self._handbook_path = handbook_path
        self._control_path = control_path
        self._excel_loader = ExcelControlLoader()
        self._vector_store = vector_store
        sections = self._load_policy_sections()
        controls = self._excel_loader.load(self._control_path)
        documents = [
            {
                "id": f"policy:{identifier}",
                "text": f"{title}\n{text}",
                "kind": "policy",
                "identifier": identifier,
                "title": title,
                "policy_text": text,
            }
            for identifier, title, text in sections
        ]
        documents.extend(
            {
                "id": f'control:{item["control_id"]}',
                "text": f'{item["name"]}\n{item["description"]}',
                "kind": "control",
                "identifier": item["control_id"],
                "title": item["name"],
                "owner": item["owner"],
                "policy_section_id": item["policy_section_id"],
            }
            for item in controls
        )
        self._vector_store.replace_documents(documents)

    def map(self, obligation: Obligation) -> dict[str, str | float | None]:
        query = f"{obligation.summary} {obligation.action_required}"
        matches = self._vector_store.search(query, limit=MAPPING_SEARCH_LIMIT)
        policy_matches = [item for item in matches if item.get("kind") == "policy"]
        control_matches = [item for item in matches if item.get("kind") == "control"]
        policy = max(
            policy_matches,
            key=lambda item: self._rank_policy_match(query, item, control_matches),
            default={},
        )
        control = max(
            control_matches,
            key=lambda item: self._rank_match(query, item),
            default={},
        )
        policy_id = policy.get("identifier")
        policy_text = policy.get("policy_text")
        policy_score = float(policy.get("similarity", "0"))
        control_id = control.get("identifier")
        control_name = control.get("title")
        control_score = float(control.get("similarity", "0"))
        if policy_id:
            linked_controls = [
                item for item in control_matches if item.get("policy_section_id") == policy_id
            ]
            if linked_controls:
                control = max(linked_controls, key=lambda item: self._rank_match(query, item))
                control_id = control.get("identifier")
                control_name = control.get("title")
                control_score = float(control.get("similarity", "0"))
            else:
                control_id = None
                control_name = None
                control_score = 0.0
        retrieval_similarity = max(policy_score, control_score)
        policy_supported = policy_score >= MIN_POLICY_MATCH_SIMILARITY or (
            self._specific_overlap(query, str(policy.get("text", ""))) >= 1
        )
        control_supported = control_score >= MIN_POLICY_MATCH_SIMILARITY or (
            self._specific_overlap(query, str(control.get("text", ""))) >= 1
        )
        gap = (
            "Existing policy/control coverage appears partial and requires officer verification."
            if policy_supported and control_supported
            else "No sufficiently relevant approved policy and control coverage was identified."
        )
        return {
            "policy_id": policy_id if policy_supported else None,
            "policy_text": policy_text if policy_supported else None,
            "control_id": control_id if control_supported else None,
            "control_name": control_name if control_supported else None,
            "retrieval_similarity": retrieval_similarity,
            "gap_summary": gap,
        }

    @classmethod
    def _rank_match(cls, query: str, candidate: dict[str, str]) -> float:
        lexical_overlap = cls._specific_overlap(query, candidate.get("text", ""))
        return float(candidate.get("similarity", "0")) + 0.15 * min(lexical_overlap, 4)

    @classmethod
    def _rank_policy_match(
        cls, query: str, policy: dict[str, str], controls: list[dict[str, str]]
    ) -> float:
        policy_id = policy.get("identifier")
        linked_control_score = max(
            (
                cls._rank_match(query, control)
                for control in controls
                if control.get("policy_section_id") == policy_id
            ),
            default=0.0,
        )
        return cls._rank_match(query, policy) + linked_control_score

    @classmethod
    def _specific_overlap(cls, query: str, candidate: str) -> int:
        return len(cls._specific_terms(query) & cls._specific_terms(candidate))

    @classmethod
    def _specific_terms(cls, text: str) -> set[str]:
        terms = set(re.findall(r"[a-z0-9]{2,}", text.casefold()))
        normalized = {
            (
                term[:-3] + "y"
                if term.endswith("ies") and len(term) > 4
                else term[:-1] if term.endswith("s") and len(term) > 4 else term
            )
            for term in terms
        }
        return normalized - cls._generic_match_terms

    def _load_policy_sections(self) -> list[tuple[str, str, str]]:
        return load_policy_sections(self._handbook_path)
