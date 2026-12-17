from typing import Any, TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt


class RecommendationReviewState(TypedDict):
    recommendation: dict[str, Any]
    automated_review: dict[str, Any]
    human_decision: dict[str, Any] | None


def human_review_node(
    state: RecommendationReviewState,
):
    decision = interrupt({
        "type": "recommendation_review",
        "recommendation": state["recommendation"],
        "automated_review": state["automated_review"],
    })

    return {
        "human_decision": decision,
    }


def build_recommendation_review_graph(checkpointer):
    builder = StateGraph(RecommendationReviewState)

    builder.add_node(
        "human_review",
        human_review_node,
    )

    builder.add_edge(
        START,
        "human_review",
    )

    builder.add_edge(
        "human_review",
        END,
    )

    return builder.compile(
        checkpointer=checkpointer,
    )