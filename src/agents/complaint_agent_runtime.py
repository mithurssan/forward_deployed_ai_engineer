from typing import Any

from src.agents.checkpointer import complaint_checkpointer
from src.agents.complaint_agent import build_complaint_agent
from src.dependencies import get_chat_model


complaint_agent: Any | None = None


async def initialize_complaint_agent() -> None:
    global complaint_agent

    model = get_chat_model()

    complaint_agent = await build_complaint_agent(
        model=model,
        checkpointer=complaint_checkpointer,
    )


def get_initialized_complaint_agent():
    if complaint_agent is None:
        raise RuntimeError(
            "Complaint agent has not been initialized."
        )

    return complaint_agent