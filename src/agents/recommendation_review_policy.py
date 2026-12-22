from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)

from src.agents.review_schemas import ReviewResult


from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)
from src.agents.review_schemas import ReviewResult


SUPERVISOR_APPROVAL_ACTIONS = {
    "close_complaint",
    "request_fee_reversal",
}


def requires_human_review(
    recommendation: InvestigationRecommendation,
    review_result: ReviewResult,
) -> bool:

    if review_result.decision != "pass":
        return False

    if not recommendation.human_review_required:
        return False

    if (
        recommendation.recommended_action.action
        not in SUPERVISOR_APPROVAL_ACTIONS
    ):
        return False
        
    if recommendation.outcome not in {
    "supported",
    "partially_supported",
    }:
        return False

    return True