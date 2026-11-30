from pathlib import Path
from typing import Any, cast
from uuid import NAMESPACE_URL, uuid5

import pandas as pd
import pymupdf
from pydantic import BaseModel

from app.agents.orchestrator import RegulatoryPipeline
from app.domain.models.document import RegulatoryDocument
from app.infrastructure.persistence.db import create_db_and_tables
from app.infrastructure.persistence.repositories import (
    SqlDocumentRepository,
    SqlFindingRepository,
    SqlObligationRepository,
)
from app.services.text import truncate_at_word_boundary

APP_DIR = Path(__file__).parents[1] / "app"
UPLOAD_DIR = Path("./app/data/circulars")


class DemoLLMClient:
    def generate_structured(self, *, prompt: str, response_schema: type[BaseModel]) -> BaseModel:
        import json
        import re

        match = re.search(r'"clauses":(\[.*?\])\}', prompt, flags=re.DOTALL)
        if not match:
            raise ValueError("Demo extractor could not read clause input.")
        clauses = json.loads(match.group(1))
        obligations = []
        action_verbs = ("must", "shall", "required to", "should")
        for clause in clauses:
            text = str(clause["text"])
            if any(verb in text.casefold() for verb in action_verbs):
                obligation = {
                    "summary": truncate_at_word_boundary(text, 180),
                    "action_required": text,
                    "responsible_party": "Compliance Operations",
                    "deadline": None,
                    "clause_reference": str(clause["clause_reference"]),
                    "confidence": 0.9,
                }
                obligations.append(obligation)
        result = {"obligations": obligations}
        return response_schema.model_validate(result)


def create_control_register() -> None:
    output = APP_DIR / "data" / "controls" / "controls.xlsx"
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        return
    records = [
        {
            "control_id": "CTRL-ACCESS-01",
            "name": "Periodic access review",
            "description": "Review user access for critical systems and retain evidence.",
            "owner": "IT Operations",
            "policy_section_id": "2",
        },
        {
            "control_id": "CTRL-PRIVACY-01",
            "name": "Personal data handling",
            "description": "Use personal data for documented purposes and approved sharing.",
            "owner": "Privacy Office",
            "policy_section_id": "4",
        },
        {
            "control_id": "CTRL-VENDOR-01",
            "name": "Vendor onboarding assessment",
            "description": "Assess third parties before onboarding.",
            "owner": "Procurement",
            "policy_section_id": "6",
        },
    ]
    pd.DataFrame(records).to_excel(output, index=False, engine="openpyxl")


def create_training_documents() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    training_cases = {
        "training_scenario_A_not_a_circular.pdf": (
            "SIMULATED TRAINING SCENARIO — NOT AN RBI CIRCULAR OR LEGAL INSTRUMENT.\n"
            "1. A regulated entity must retain access-review evidence for critical systems "
            "and make it available to its compliance function."
        ),
        "training_scenario_B_not_a_circular.pdf": (
            "SIMULATED TRAINING SCENARIO — NOT A SEBI CIRCULAR OR LEGAL INSTRUMENT.\n"
            "1. An entity shall document a retention and deletion schedule for personal data "
            "and assign an accountable owner."
        ),
        "training_scenario_C_not_a_circular.pdf": (
            "SIMULATED TRAINING SCENARIO — NOT AN IRDAI CIRCULAR OR LEGAL INSTRUMENT.\n"
            "1. A regulated entity must review third-party privacy safeguards periodically "
            "and retain evidence of the review."
        ),
    }
    repository = SqlDocumentRepository()
    existing_hashes = {item.content_hash for item in repository.list()}
    for filename, text in training_cases.items():
        document_id = str(uuid5(NAMESPACE_URL, f"compliance-demo:{filename}"))
        path = UPLOAD_DIR / f"{document_id}.pdf"
        if not path.exists():
            pdf_api = cast(Any, pymupdf)
            document = pdf_api.open()
            page = document.new_page()
            page.insert_textbox(pdf_api.Rect(55, 55, 555, 750), text, fontsize=11)
            content = document.tobytes()
            document.close()
            path.write_bytes(content)
        else:
            content = path.read_bytes()
        import hashlib

        content_hash = hashlib.sha256(content).hexdigest()
        if content_hash not in existing_hashes:
            repository.save(
                RegulatoryDocument(id=document_id, filename=filename, content_hash=content_hash)
            )


def main() -> None:
    create_db_and_tables()
    create_control_register()
    create_training_documents()
    result = RegulatoryPipeline(
        DemoLLMClient(),
        SqlDocumentRepository(),
        SqlObligationRepository(),
        SqlFindingRepository(),
    ).run()
    print(f"Demo pipeline complete: {result}")
    print("Seeded sources are simulated training scenarios, not authentic regulator documents.")


if __name__ == "__main__":
    main()
