import re
from pathlib import Path

from app.core.constants import MAPPING_SEARCH_LIMIT, MIN_POLICY_MATCH_SIMILARITY
from app.domain.models.obligation import Obligation
from app.domain.ports.vector_store import VectorStore
from app.infrastructure.parsing.excel_loader import ExcelControlLoader


class ObligationMapperAgent:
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
        policy = max(policy_matches, key=lambda item: float(item["similarity"]), default={})
        control = max(control_matches, key=lambda item: float(item["similarity"]), default={})
        policy_id = policy.get("identifier")
        policy_text = policy.get("policy_text")
        policy_score = float(policy.get("similarity", "0"))
        control_id = control.get("identifier")
        control_name = control.get("title")
        control_score = float(control.get("similarity", "0"))
        retrieval_similarity = max(policy_score, control_score)
        policy_supported = policy_score >= MIN_POLICY_MATCH_SIMILARITY
        control_supported = control_score >= MIN_POLICY_MATCH_SIMILARITY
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

    def _load_policy_sections(self) -> list[tuple[str, str, str]]:
        content = self._handbook_path.read_text(encoding="utf-8")
        chunks = re.split(r"(?m)^##\s+", content)
        sections: list[tuple[str, str, str]] = []
        for chunk in chunks:
            lines = chunk.strip().splitlines()
            if not lines:
                continue
            title = lines[0].strip()
            section_id = title.split(".", maxsplit=1)[0].strip()
            sections.append((section_id, title, "\n".join(lines[1:]).strip()))
        return sections
