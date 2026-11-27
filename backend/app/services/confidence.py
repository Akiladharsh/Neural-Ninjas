from app.core.constants import (
    CITATION_CONFIDENCE_WEIGHT,
    LLM_CONFIDENCE_WEIGHT,
    RETRIEVAL_CONFIDENCE_WEIGHT,
)


def calculate_confidence(
    llm_self_score: float, retrieval_similarity: float, citation_verified: bool
) -> float:
    score = (
        LLM_CONFIDENCE_WEIGHT * llm_self_score
        + RETRIEVAL_CONFIDENCE_WEIGHT * retrieval_similarity
        + CITATION_CONFIDENCE_WEIGHT * float(citation_verified)
    )
    return round(max(0.0, min(1.0, score)), 3)
