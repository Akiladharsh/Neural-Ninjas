from app.infrastructure.parsing.clause_splitter import ClauseSplitter


def test_splitter_preserves_parenthesized_subclause_references() -> None:
    clauses = ClauseSplitter().split(
        [
            {
                "page_number": 1,
                "text": "7(1) Keep the record.\n7(2) Submit the report.",
            }
        ]
    )

    assert [clause["clause_reference"] for clause in clauses] == ["7(1)", "7(2)"]
