from typing import Any

from src.agents.checkpointer import (
    investigation_checkpointer,
)
from src.agents.investigation_agent import (
    build_investigation_agent,
)
from src.agents.investigation_formatter import (
    InvestigationFormatter,
)
from src.agents.checkpointer import approval_checkpointer

from src.agents.recommendation_review_graph import (
    build_recommendation_review_graph,
)
from src.agents.reviewer_agent import ReviewerAgent
from src.dependencies import get_chat_model


investigation_agent: Any | None = None
investigation_formatter: InvestigationFormatter | None = None
reviewer_agent: ReviewerAgent | None = None
recommendation_review_graph: Any | None = None


async def initialize_investigation_agent() -> None:
    global investigation_agent
    global investigation_formatter
    global reviewer_agent
    global recommendation_review_graph

    model = get_chat_model()

    investigation_agent = await build_investigation_agent(
        model=model,
        checkpointer=investigation_checkpointer,
    )

    investigation_formatter = InvestigationFormatter(
        model=model,
    )

    reviewer_agent = ReviewerAgent(
        model=model,
    )
    
    recommendation_review_graph = (
    build_recommendation_review_graph(
        checkpointer=approval_checkpointer,
    )
)

def get_initialized_recommendation_review_graph() -> Any:
    if recommendation_review_graph is None:
        raise RuntimeError(
            "Recommendation review graph has not been initialized."
        )

    return recommendation_review_graph



def get_initialized_investigation_agent() -> Any:
    if investigation_agent is None:
        raise RuntimeError(
            "Investigation agent has not been initialized."
        )

    return investigation_agent


def get_initialized_investigation_formatter(
) -> InvestigationFormatter:
    if investigation_formatter is None:
        raise RuntimeError(
            "Investigation formatter has not been initialized."
        )

    return investigation_formatter


def get_initialized_reviewer_agent() -> ReviewerAgent:
    if reviewer_agent is None:
        raise RuntimeError(
            "Reviewer agent has not been initialized."
        )

    return reviewer_agent