from typing import Any

from src.agents.checkpointer import policy_checkpointer
from src.agents.policy_agent import build_policy_agent
from src.dependencies import get_chat_model


policy_agent: Any | None = None


async def initialize_policy_agent() -> None:
    global policy_agent

    model = get_chat_model()

    policy_agent = await build_policy_agent(
        model=model,
        checkpointer=policy_checkpointer,
    )


def get_initialized_policy_agent():
    if policy_agent is None:
        raise RuntimeError(
            "Policy agent has not been initialized."
        )

    return policy_agent