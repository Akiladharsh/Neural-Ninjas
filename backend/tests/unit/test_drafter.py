from app.agents.drafter import ActionDrafterAgent
from app.domain.models.obligation import Citation, Obligation


def test_draft_separates_policy_clause_from_owner_task() -> None:
    obligation = Obligation(
        id="obligation-1",
        source_document_id="document-1",
        summary="Retain evidence",
        action_required="Control owners retain evidence for seven years.",
        responsible_party="Operations",
        citation=Citation(
            document_name="source.pdf",
            clause_reference="Page 1",
            source_text="Retain evidence.",
        ),
        confidence=0.8,
    )

    draft = ActionDrafterAgent().draft(obligation, "Control owners retain evidence.")

    assert draft["proposed_policy_text"] == (
        "Control owners retain evidence.\n\nControl owners retain evidence for seven years."
    )
    assert draft["task"] == "Control owners retain evidence for seven years. Owner: Operations."
