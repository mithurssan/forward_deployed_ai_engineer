from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


complaint_checkpointer = InMemorySaver()
policy_checkpointer = InMemorySaver()


def create_persistent_checkpointer(database_name: str):
    return AsyncSqliteSaver.from_conn_string(
        database_name
    )