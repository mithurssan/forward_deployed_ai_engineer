from typing import Any

from src.agents.checkpointer import (
    investigation_checkpointer,
)
from src.agents.investigation_agent import (
    build_investigation_agent,
)
from src.dependencies import get_chat_model


investigation_agent: Any | None = None


async def initialize_investigation_agent() -> None:
    global investigation_agent

    model = get_chat_model()

    investigation_agent = await build_investigation_agent(
        model=model,
        checkpointer=investigation_checkpointer,
    )


def get_initialized_investigation_agent():
    if investigation_agent is None:
        raise RuntimeError(
            "Investigation agent has not been initialized."
        )

    return investigation_agent