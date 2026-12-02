import json
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from langchain_core.messages import ToolMessage
from pydantic import BaseModel, Field
from src.agents.checkpointer import complaint_checkpointer

from src.agents.complaint_agent import build_complaint_agent
from src.dependencies import (
    get_chat_model,
    get_complaint_service,
)
from src.services.complaint_service import ComplaintService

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
        text_parts = []

        for block in content:
            if (
                isinstance(block, dict)
                and block.get("type") == "text"
            ):
                text = block.get("text")

                if text:
                    text_parts.append(text)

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
                return json.loads(content)
            except json.JSONDecodeError:
                return {
                    "result": content,
                }

    return None

@router.post(
    "/complaints/agent",
    response_model=ComplaintAgentResponse,
)
def ask_complaint_agent(
    request: ComplaintAgentRequest,
    service: ComplaintService = Depends(get_complaint_service),
    model=Depends(get_chat_model),
):
    agent = build_complaint_agent(
        model=model,
        service=service,
        checkpointer=complaint_checkpointer,
    )

    result = agent.invoke({
        "messages": [
            {
                "role": "user",
                "content": request.message,
            }
        ]
    },
    config = {
        "configurable": {
            "thread_id": str(request.thread_id),
        }
    },
    )
    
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