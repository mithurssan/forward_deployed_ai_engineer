from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)

from src.agents.review_schemas import ReviewResult


def requires_human_review(
    recommendation: InvestigationRecommendation,
    review_result: ReviewResult,
) -> bool:

    if review_result.decision != "pass":
        return False

    if not recommendation.human_review_required:
        return False

    return True