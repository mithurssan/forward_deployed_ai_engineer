from typing import Any
from uuid import UUID
import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.agents.investigation_agent_runtime import (
    get_initialized_investigation_agent,
    get_initialized_investigation_formatter,
    get_initialized_reviewer_agent,
)
from src.agents.investigation_schemas import (
    InvestigationRecommendation,
)
from langchain_google_genai.chat_models import (
    GoogleRateLimitError,
)
from src.agents.review_schemas import ReviewResult

logger = logging.getLogger(__name__)
router = APIRouter()


class InvestigationAgentRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: UUID


class InvestigationAgentResponse(BaseModel):
    message: str
    recommendation: InvestigationRecommendation
    review: ReviewResult


def extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts: list[str] = []

        for block in content:
            if isinstance(block, str):
                text_parts.append(block)

            elif (
                isinstance(block, dict)
                and isinstance(block.get("text"), str)
            ):
                text_parts.append(block["text"])

        return "\n".join(text_parts)

    return str(content)


@router.post(
    "/investigations/agent",
    response_model=InvestigationAgentResponse,
)
async def ask_investigation_agent(
    request: InvestigationAgentRequest,
):
    try:
        agent = get_initialized_investigation_agent()
        formatter = get_initialized_investigation_formatter()
        reviewer = get_initialized_reviewer_agent()

    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    try:
        result = await agent.ainvoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": request.message,
                    }
                ]
            },
            config={
                "configurable": {
                    "thread_id": str(
                        request.thread_id
                    ),
                },
                "recursion_limit": 10,
            },
        )

        messages = result["messages"]
        final_message = messages[-1]

        investigation_text = extract_text(
            final_message.content
        )

        if not investigation_text.strip():
            raise ValueError(
                "The investigation supervisor returned "
                "an empty final response."
            )

        recommendation = await formatter.format(
            investigation_text
        )
        review = await reviewer.review(
            recommendation
        )

    except GoogleRateLimitError as exc:
        logger.warning(
            "Gemini rate limit exceeded.",
            exc_info=True,
        )

        raise HTTPException(
            status_code=429,
            detail=(
                "The investigation temporarily exceeded "
                "the AI model quota. Please wait and retry."
            ),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Investigation agent execution failed."
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Investigation agent request failed: "
                f"{type(exc).__name__}: {exc}"
            ),
        ) from exc

    return {
        "message": recommendation.summary,
        "recommendation": recommendation,
        "review": review,
    }