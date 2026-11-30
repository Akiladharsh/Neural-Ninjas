from pathlib import Path

from app.application.qa_service import PolicyQAService


class PublishedPolicyRepo:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def publish(self, _: object) -> None:
        return

    def withdraw(self, _: str) -> None:
        return

    def list_approved(self) -> list[dict[str, str]]:
        return self.items


def test_qa_answers_from_handbook_and_cites_the_source() -> None:
    service = PolicyQAService(
        Path(__file__).parents[2] / "app" / "data" / "policies" / "handbook.md",
        PublishedPolicyRepo(),
    )

    result = service.answer("How should teams handle personal data?")

    assert "documented business purposes" in str(result["answer"])
    assert result["sources"][0]["section_id"] == "4"


def test_qa_does_not_infer_an_answer_from_unapproved_findings() -> None:
    policies = PublishedPolicyRepo()
    pending_findings = [
        {
            "finding_id": "pending-finding",
            "policy_section_id": "9",
            "clause_text": "The secret code is 12345.",
        }
    ]
    service = PolicyQAService(
        Path(__file__).parents[2] / "app" / "data" / "policies" / "handbook.md",
        policies,
    )

    result = service.answer("What is the secret code?")

    assert pending_findings[0]["clause_text"] not in str(result["answer"])
    assert result["sources"] == []
    assert "does not answer" in str(result["answer"])
