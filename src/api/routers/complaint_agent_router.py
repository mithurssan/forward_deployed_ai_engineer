# src/api/complaint_agent_router.py

import json

from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException
from langchain_core.messages import ToolMessage
from pydantic import BaseModel, Field

from src.agents.complaint_agent_runtime import (
    get_initialized_complaint_agent,
)


router = APIRouter()


class ComplaintAgentRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: UUID


class ComplaintAgentResponse(BaseModel):
    message: str
    data: dict[str, Any] | list[Any] | None = None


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


def extract_tool_data(
    messages: list[Any],
) -> dict[str, Any] | list[Any] | None:
    for message in reversed(messages):
        if not isinstance(message, ToolMessage):
            continue

        content = message.content

        if isinstance(content, (dict, list)):
            return content

        if isinstance(content, str):
            try:
                parsed_content = json.loads(content)

                if isinstance(parsed_content, (dict, list)):
                    return parsed_content

                return {
                    "result": parsed_content,
                }

            except json.JSONDecodeError:
                return {
                    "result": content,
                }

    return None


@router.post(
    "/complaints/agent",
    response_model=ComplaintAgentResponse,
)
async def ask_complaint_agent(
    request: ComplaintAgentRequest,
):
    try:
        agent = get_initialized_complaint_agent()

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
                    "thread_id": str(request.thread_id),
                }
            },
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Complaint agent request failed.",
        ) from exc

    messages = result["messages"]
    final_message = messages[-1]

    answer_text = extract_text(final_message.content)
    complaint_data = extract_tool_data(messages)

    if (
        isinstance(complaint_data, dict)
        and complaint_data.get("success") is True
        and "data" in complaint_data
    ):
        complaint_data = complaint_data["data"]

    return {
        "message": answer_text,
        "data": complaint_data,
    }