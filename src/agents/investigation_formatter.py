from langchain_core.messages import HumanMessage

from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)


FORMATTER_INSTRUCTIONS = """
Convert the supplied completed investigation into an
InvestigationRecommendation.


GENERAL RULES

1. Use only information present in the supplied investigation.
2. Do not retrieve new information.
3. Do not invent complaint facts, policy rules or citations.
4. Keep verified facts separate from generated analysis.
5. Copy policy citation metadata exactly when available.
6. Put unavailable required information in missing_evidence.
7. Put conflicting evidence in contradictory_evidence.
8. The recommended action is advisory only.
9. Do not claim that a proposed action has been executed.
10. Use confidence values between 0 and 1.
11. If the evidence is insufficient, use the
    insufficient_evidence outcome.
12. A controlled action must set human_review_required to true.
13. Controlled actions include:
    - update_status;
    - close_complaint;
    - request_fee_reversal;
    - exception-based escalation.


OUTCOME RULES

The outcome must be exactly one of:

- supported
- partially_supported
- not_supported
- insufficient_evidence

Do not use outcome values such as:

- compliant
- non_compliant
- approved
- rejected
- no_action_required

If the investigation says "compliant", convert that only when the
supplied evidence actually supports the compliance conclusion.

If policy evidence does not govern the issue being evaluated, use
insufficient_evidence for the policy conclusion unless the factual
record independently establishes the requested outcome.


ACTION REQUEST RULES

For a status update recommendation:

1. Preserve the complaint ID.
2. Preserve the current status.
3. Preserve the requested target status.
4. Preserve the user's stated reason when it appears in the supplied
   investigation.
5. Use recommended_action.action = "update_status".
6. Set recommended_action.target_status to the requested target
   status.
7. Set human_review_required to true.
8. Set human_review_reason to explain that changing complaint status
   is a controlled action.


NO-ACTION RULES

Use recommended_action.action = "no_action" when the supplied
investigation establishes that no change is required.

For example, no_action may be appropriate when the complaint is
already in the requested target status.

When action is no_action:

1. recommended_action.target_status must be null.
2. human_review_required should normally be false.
3. human_review_reason must be null when human review is false.
4. The reason must explain why no action is necessary.
5. Do not claim that a previous transition was policy compliant
   unless the supplied policy evidence governs that transition.


POLICY EVIDENCE RULES

When policy evidence was not requested or retrieved:

1. Set policy_findings to an empty list.
2. Set policy_citations to an empty list.
3. Do not insert statements such as "None required" into
   policy_findings.

When policy evidence was retrieved:

1. Preserve every substantive finding supported by the supplied
   investigation.
2. Preserve the corresponding chunk_id.
3. Preserve title, heading, source and version whenever supplied.
4. Do not manufacture unavailable citation metadata.
5. Do not claim that a policy governs a status transition if the
   supplied policy finding only covers closure or reopening.


CONTRADICTORY EVIDENCE RULES

When contradictory evidence exists:

1. Preserve it in contradictory_evidence.
2. Do not automatically treat every contradiction as blocking the
   recommended action.
3. State whether the supplied investigation establishes that the
   contradiction directly affects the proposed action.
4. If that relationship is not established, leave the contradiction
   for the human reviewer to consider.


EVIDENCE-SEPARATION RULES

Place only recorded operational facts in verified_facts.

Place only retrieved policy requirements in policy_findings.

Place all interpretation, comparison and reasoning in
generated_analysis.

Do not place statements such as "the action is compliant" inside
verified_facts unless that exact conclusion was itself retrieved as a
recorded fact.

Do not transform generated assumptions into verified facts.
"""


class InvestigationFormatter:
    def __init__(self, model):
        self.structured_model = (
            model.with_structured_output(
                InvestigationRecommendation
            )
        )

    async def format(
        self,
        investigation_text: str,
    ) -> InvestigationRecommendation:
        message = HumanMessage(
            content=(
                f"{FORMATTER_INSTRUCTIONS}\n\n"
                "Completed investigation:\n\n"
                f"{investigation_text}"
            )
        )

        return await self.structured_model.ainvoke(
            [message]
        )