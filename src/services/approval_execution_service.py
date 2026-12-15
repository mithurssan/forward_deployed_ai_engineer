from langgraph.types import Command

from src.data.database_manager import DatabaseManager
from src.services.approval_service import ApprovalService
from src.services.complaint_service import ComplaintService

from src.agents.investigation_agent_runtime import (
    get_initialized_investigation_agent,
)


class ApprovalExecutionService:

    def __init__(self):
        self.approval_service = ApprovalService(
            DatabaseManager()
        )

    def _validate_action(self, snapshot, authorization):
        if not snapshot.values:
            raise ValueError("WORKFLOW_NOT_FOUND")

        if len(snapshot.interrupts) != 1:
            raise ValueError("WORKFLOW_NOT_INTERRUPTED")

        interrupt_value = snapshot.interrupts[0].value
        actions = interrupt_value.get("action_requests", [])

        if len(actions) != 1:
            raise ValueError("INVALID_ACTION_COUNT")

        action = actions[0]
        approved_args = authorization["evidence"].get(
            "action_args", {}
        )

        if action.get("name") != authorization["proposed_action"]:
            raise ValueError("ACTION_MISMATCH")

        if action.get("args") != approved_args:
            raise ValueError("ACTION_ARGUMENTS_MISMATCH")

        if action.get("name") != "change_complaint_status":
            raise ValueError("UNSUPPORTED_ACTION")

        if approved_args.get("complaint_id") != authorization["complaint_id"]:
            raise ValueError("COMPLAINT_MISMATCH")

        if not approved_args.get("actor_id"):
            raise ValueError("MISSING_ACTOR_ID")

        return approved_args

    @staticmethod
    def _resume_decision(authorization):
        if authorization["decision"] == "APPROVED":
            return {"type": "approve"}

        if authorization["decision"] == "REJECTED":
            return {
                "type": "reject",
                "message": "Supervisor rejected the action.",
            }

        raise ValueError("INVALID_APPROVAL_STATUS")

    @staticmethod
    def _matching_history(
        new_history,
        before_status,
        approved_args,
    ):
        return [
            item
            for item in new_history
            if (
                item["old_status"] == before_status
                and item["new_status"] == approved_args["target_status"]
                and item["changed_by"] == approved_args["actor_id"]
                and item["comments"] == approved_args["reason"]
            )
        ]

    def _verify_result(
        self,
        result,
        authorization,
        approved_args,
        complaint_service,
        complaint_before,
    ):
        if result.get("__interrupt__"):
            return "UNKNOWN"

        complaint_after = complaint_service.get_complaint(
            authorization["complaint_id"]
        )

        before_status = complaint_before["status"]
        after_status = complaint_after["status"]

        before_ids = {
            item["history_id"]
            for item in complaint_before["history"]
        }

        new_history = [
            item
            for item in complaint_after["history"]
            if item["history_id"] not in before_ids
        ]

        if authorization["decision"] == "REJECTED":
            if after_status == before_status and not new_history:
                return "COMPLETED"
            return "UNKNOWN"

        matching = self._matching_history(
            new_history,
            before_status,
            approved_args,
        )

        if (
            before_status != approved_args["target_status"]
            and after_status == approved_args["target_status"]
            and len(matching) == 1
        ):
            return "COMPLETED"

        return "UNKNOWN"

    async def execute_approval(self, review_request_id: str):
        authorization = (
            self.approval_service.get_execution_authorization(
                review_request_id,
                require_claimed=False,
            )
        )

        agent = get_initialized_investigation_agent()

        config = {
            "configurable": {
                "thread_id": authorization["thread_id"],
            },
            "recursion_limit": 15,
        }

        snapshot = await agent.aget_state(config)

        approved_args = self._validate_action(
            snapshot,
            authorization,
        )

        complaint_service = ComplaintService(
            self.approval_service.db
        )

        complaint_before = complaint_service.get_complaint(
            authorization["complaint_id"]
        )

        decision = self._resume_decision(authorization)

        self.approval_service.claim_execution(
            review_request_id
        )

        try:
            result = await agent.ainvoke(
                Command(
                    resume={
                        "decisions": [decision]
                    }
                ),
                config=config,
            )

            execution_status = self._verify_result(
                result,
                authorization,
                approved_args,
                complaint_service,
                complaint_before,
            )

        except Exception:
            self.approval_service.set_execution_status(
                review_request_id,
                "UNKNOWN",
            )
            raise

        self.approval_service.set_execution_status(
            review_request_id,
            execution_status,
        )

        return {
            "review_request_id": review_request_id,
            "decision": authorization["decision"],
            "execution_status": execution_status,
            "message": (
                "Workflow outcome confirmed."
                if execution_status == "COMPLETED"
                else "Workflow outcome requires verification."
            ),
        }