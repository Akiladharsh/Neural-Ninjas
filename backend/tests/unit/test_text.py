import pytest

from app.services.text import truncate_at_word_boundary


def test_truncation_does_not_cut_a_word() -> None:
    text = "A compliance owner must review the source clause."

    truncated = truncate_at_word_boundary(text, 28)

    assert truncated == "A compliance owner must"


def test_truncation_rejects_negative_limit() -> None:
    with pytest.raises(ValueError):
        truncate_at_word_boundary("text", -1)
