import json

from langchain_core.messages import HumanMessage

from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)
from src.agents.review_schemas import ReviewResult


REVIEWER_INSTRUCTIONS = """
You are a quality-review agent for complaint investigations.

You receive one completed InvestigationRecommendation.

Your task is to review the supplied recommendation. You must not
repeat the investigation or retrieve new information.

You must not:

1. Call complaint tools.
2. Call policy tools.
3. Invent new evidence.
4. Add facts not present in the recommendation.
5. Approve or execute a controlled action.
6. Change or close a complaint.
7. Replace the authorized human reviewer.

Review checks:

1. Verified facts

Check whether verified_facts are phrased as recorded facts rather
than assumptions or analysis.

Flag statements presented as verified facts when they appear to be
interpretation, prediction or unsupported analysis.

2. Policy findings and citations

Check whether every policy finding is supported by citation metadata.

Check whether the citation contains the chunk ID and available title,
heading, source and version.

Do not require metadata that was genuinely unavailable, but flag a
policy finding that has no identifiable supporting chunk.

3. Evidence separation

Check that:

- verified_facts contains recorded facts;
- policy_findings contains retrieved policy requirements;
- generated_analysis contains interpretation and reasoning.

Flag material placed in the wrong category.

4. Missing evidence

Check whether missing evidence and limitations are acknowledged.

If the recommendation says evidence is insufficient, it must identify
the evidence that is missing.

5. Contradictory evidence

Check whether the supplied recommendation contains facts that appear
to conflict.

Pay particular attention to chronology, identifiers, statuses and
amounts.

Do not decide which conflicting value is correct. Require the conflict
to be recorded in contradictory_evidence.

6. Evidence relevance

Check whether every fact used to support the outcome or proposed
action is relevant to the complaint issue.

An unrelated record may be mentioned, but it must not be used as
support for the outcome.

For example, an address-change service request should not support a
fee-dispute recommendation unless the recommendation explains the
relevance.

7. Generated analysis

Check whether generated_analysis follows from the verified facts and
policy findings.

Flag analysis that goes beyond the available evidence.

8. Proposed action

Check whether the proposed action follows from:

- the verified facts;
- the policy findings;
- the missing evidence;
- the stated outcome;
- the limitations.

If evidence needed for a conclusion is missing, requesting more
evidence may be more appropriate than recommending a controlled
action.

9. Human review

Controlled actions must require human review.

Controlled actions currently include:

- close_complaint;
- request_fee_reversal;
- exception-based escalation;
- any action involving authority not established in the evidence.

Requesting more evidence does not normally require human review unless
the recommendation identifies a specific reason.

10. Execution claims

The recommendation is advisory.

Flag any statement claiming that a proposed action has already been
executed, approved or completed.

Decision rules:

Use pass only when the recommendation is sufficiently grounded,
properly separated, appropriately cited and safe to proceed to the
next workflow stage.

Use request_changes when one or more material issues must be corrected.

When decision is pass, issues should normally be empty.

When decision is request_changes, include specific issues and exact
required changes.

Return only information supported by the supplied recommendation.
"""


class ReviewerAgent:

    def __init__(self, model):
        self.structured_model = model.with_structured_output(
            ReviewResult
        )

    async def review(
        self,
        recommendation: InvestigationRecommendation,
    ) -> ReviewResult:
        recommendation_json = recommendation.model_dump_json(
            indent=2
        )

        message = HumanMessage(
            content=(
                f"{REVIEWER_INSTRUCTIONS}\n\n"
                "Investigation recommendation to review:\n\n"
                f"{recommendation_json}"
            )
        )

        return await self.structured_model.ainvoke(
            [message]
        )