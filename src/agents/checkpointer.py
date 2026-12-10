from langgraph.checkpoint.memory import InMemorySaver

complaint_checkpointer = InMemorySaver()
policy_checkpointer = InMemorySaver()
investigation_checkpointer = InMemorySaver()
approval_checkpointer = InMemorySaver()