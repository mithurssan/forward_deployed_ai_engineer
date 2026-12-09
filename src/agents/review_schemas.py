from typing import Literal

from pydantic import BaseModel, Field


class ReviewIssue(BaseModel):
    category: Literal[
        "unsupported_fact",
        "unsupported_policy_finding",
        "missing_citation",
        "missing_evidence",
        "contradictory_evidence",
        "irrelevant_evidence",
        "unsupported_analysis",
        "inappropriate_action",
        "human_review_error",
        "other",
    ] = Field(
        description="The type of issue identified by the reviewer."
    )

    description: str = Field(
        description="Clear explanation of the review issue."
    )

    affected_field: str | None = Field(
        default=None,
        description=(
            "The InvestigationRecommendation field affected by "
            "the issue."
        ),
    )

    required_change: str = Field(
        description=(
            "The change needed before the recommendation can pass."
        )
    )


class ReviewResult(BaseModel):
    decision: Literal[
        "pass",
        "request_changes",
    ] = Field(
        description=(
            "Whether the recommendation passes review or requires "
            "changes."
        )
    )

    summary: str = Field(
        description="Concise summary of the review outcome."
    )

    issues: list[ReviewIssue] = Field(
        default_factory=list,
        description=(
            "Issues identified in the investigation recommendation."
        ),
    )

    strengths: list[str] = Field(
        default_factory=list,
        description=(
            "Parts of the recommendation that are properly supported."
        ),
    )

    evidence_separation_valid: bool = Field(
        description=(
            "Whether verified facts, policy evidence and generated "
            "analysis are clearly separated."
        )
    )

    policy_citations_valid: bool = Field(
        description=(
            "Whether policy findings have sufficient citation metadata."
        )
    )

    missing_evidence_acknowledged: bool = Field(
        description=(
            "Whether important missing evidence is acknowledged."
        )
    )

    proposed_action_supported: bool = Field(
        description=(
            "Whether the proposed action follows from the available "
            "evidence and stated limitations."
        )
    )

    human_review_classification_valid: bool = Field(
        description=(
            "Whether human_review_required is appropriate for the "
            "proposed action."
        )
    )

    reviewer_confidence: float = Field(
        ge=0,
        le=1,
        description=(
            "Confidence in the review result from 0 to 1."
        ),
    )