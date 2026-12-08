from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.agents.investigation_agent_runtime import (
    get_initialized_investigation_agent,
)


router = APIRouter()


class InvestigationAgentRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: UUID


class InvestigationAgentResponse(BaseModel):
    message: str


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
                }
            },
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Investigation agent request failed.",
        ) from exc

    final_message = result["messages"][-1]

    return {
        "message": extract_text(
            final_message.content
        ),
    }