from langchain_core.messages import HumanMessage

from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)


FORMATTER_INSTRUCTIONS = """
Convert the supplied completed investigation into an
InvestigationRecommendation.

Rules:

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
13. Controlled actions include close_complaint,
    request_fee_reversal and exception-based escalation.

"""


class InvestigationFormatter:

    def __init__(self, model):
        self.structured_model = model.with_structured_output(
            InvestigationRecommendation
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