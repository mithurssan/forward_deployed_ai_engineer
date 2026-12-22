from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi.encoders import jsonable_encoder
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
from datetime import date, datetime, timezone
from dateutil.relativedelta import relativedelta

load_dotenv()

from src.dependencies import get_complaint_service
from src.domain.errors import (
    AccountNotFound,
    ApprovalRequired,
    ComplaintNotFound,
    CustomerNotFound,
    ForbiddenRole,
    InvalidTransition,
)

mcp = FastMCP(
    "Complaint Management",
    host="127.0.0.1",
    port=8001,
    json_response=True,
    stateless_http=True,
)

COMPLAINT_ERRORS = (
    AccountNotFound,
    ApprovalRequired,
    ComplaintNotFound,
    CustomerNotFound,
    ForbiddenRole,
    InvalidTransition,
)

def success(data: Any) -> dict[str, Any]:
    return {
        "success": True,
        "data": jsonable_encoder(data),
    }


def failure(error: Exception) -> dict[str, Any]:
    return {
        "success": False,
        "error_type": type(error).__name__,
        "error": str(error),
    }

@mcp.tool()
def get_customer(
    customer_id: str,
) -> dict[str, Any]:
    """
    Retrieve one customer's details using the exact customer ID.

    customer_id must use the CUSxxx format, such as CUS001.

    Use when the user asks for customer details, profile or
    contact information. Do not use this to retrieve complaints;
    use get_customer_complaint_history for that.
    """
    service = get_complaint_service()

    try:
        result = service.get_customer(customer_id)
        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def get_accounts(
    customer_id: str,
) -> dict[str, Any]:
    """
    Retrieve all accounts belonging to one customer.

    customer_id must use the CUSxxx format, such as CUS001.

    Use when the user asks for a customer's accounts or account IDs.
    Do not use this to retrieve complaints; use
    get_customer_complaint_history for that.
    """
    service = get_complaint_service()

    try:
        result = service.get_accounts(customer_id)
        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def get_account_fees(
    account_id: str,
) -> dict[str, Any]:
    """
    Retrieve recorded fees charged to a specific account.

    Use during fee-dispute investigations to verify:
    - Fee amounts and types.
    - Charge dates.
    - Whether a fee is marked as reversed.

    This tool is read-only.
    It does not determine whether a fee was charged correctly.
    """
    service = get_complaint_service()

    try:
        result = service.get_account_fees(account_id)
        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def get_account_transactions(
    account_id: str,
) -> dict[str, Any]:
    """
    Retrieve recorded transactions for a specific account.

    Use during investigations requiring transaction evidence,
    including fee disputes.

    Returns transaction amounts, dates, descriptions
    and available balance information.

    This tool is read-only.
    """
    service = get_complaint_service()

    try:
        result = service.get_account_transactions(account_id)
        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def get_complaint(
    complaint_id: str,
) -> dict[str, Any]:
    """
    Retrieve one complaint using its exact complaint ID.

    Use when the user asks for complaint details, status, history,
    priority, dates, category or linked service requests.
    """
    service = get_complaint_service()

    try:
        result = service.get_complaint(complaint_id)
        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)


@mcp.tool()
def get_customer_complaint_history(
    customer_id: str,
) -> dict[str, Any]:
    """
    Retrieve all complaints associated with a customer.

    customer_id must use the CUSxxx format, such as CUS001.

    Use when the user asks for a customer's complaint history,
    previous complaints or complaints belonging to a customer.
    """
    service = get_complaint_service()

    try:
        result = service.get_customer_complaint_history(
            customer_id
        )

        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)


@mcp.tool()
def create_complaint(
    customer_id: str,
    account_id: str,
    category: str,
    channel: str,
    priority: str,
    complaint_text: str,
) -> dict[str, Any]:
    """
    Create a new complaint.

    Use only when the user explicitly asks to raise, create,
    submit, register or log a complaint.

    Required information:
    customer ID, account ID, category, channel, priority
    and complaint text.
    """
    service = get_complaint_service()

    try:
        complaint_id = service.create_complaint(
            customer_id=customer_id,
            account_id=account_id,
            category=category,
            channel=channel,
            priority=priority,
            complaint_text=complaint_text,
        )

        return success(
            {
                "complaint_id": complaint_id,
                "message": "Complaint created successfully.",
            }
        )

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def validate_complaint_status_change(
    complaint_id: str,
    target_status: str,
    role: str,
) -> dict[str, Any]:
    """
    Validate a proposed complaint status change.

    Use this tool before requesting human approval for
    change_complaint_status.

    Checks:
    - Complaint exists.
    - Current status permits the target status.
    - Role is authorised for the transition.

    This tool does not update the complaint.
    """

    service = get_complaint_service()

    try:
        result = service.validate_status_change(
            complaint_id=complaint_id,
            target_status=target_status,
            role=role,
        )

        return success(result)

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def change_complaint_status(
    complaint_id: str,
    target_status: str,
    reason: str,
    role: str,
    actor_id: str | None = None,
) -> dict[str, Any]:
    """
    Change an existing complaint to a non-closed status.

    Use when the user explicitly asks to change a complaint's
    status.

    Do not use this tool to close a complaint.

    Valid roles are Analyst and Supervisor.
    """
    service = get_complaint_service()

    try:
        result = service.change_status(
            complaint_id=complaint_id,
            target_status=target_status,
            reason=reason,
            role=role,
            actor_id=actor_id,
        )

        return success(result)

    except ValueError as exc:
        return {
            "success": False,
            "error_type": "InvalidStatusOrRole",
            "error": str(exc),
        }

    except COMPLAINT_ERRORS as exc:
        return failure(exc)

@mcp.tool()
def check_complaint_escalation(
    complaint_id: str,
) -> dict[str, Any]:
    """
    Check whether a complaint requires escalation.

    Escalation is recommended when:
    - Status is OPEN.
    - Received date is more than one year old.

    This tool does not change complaint status.
    """

    service = get_complaint_service()

    try:
        complaint = service.get_complaint(complaint_id)

        one_year_ago = (
            datetime.now(timezone.utc).date()
            - relativedelta(years=1)
        )

        should_escalate = (
            complaint["status"] == "OPEN"
            and complaint["received_at"].date() < one_year_ago
        )

        return success({
            "complaint_id": complaint_id,
            "escalation_required": should_escalate,
            "message": (
                "Escalate this complaint."
                if should_escalate
                else "Escalation is not required."
            ),
        })

    except COMPLAINT_ERRORS as exc:
        return failure(exc)


@mcp.tool()
def close_complaint(
    complaint_id: str,
    compensation_cad: str = "0",
    role: str = "Supervisor",
    actor_id: str | None = None,
) -> dict[str, Any]:
    """
    Close an existing complaint.

    Use only when the user explicitly asks to close a complaint.

    Only a Supervisor can close a complaint.

    compensation_cad must be a decimal string such as
    "0", "25.00" or "100.50".
    """
    service = get_complaint_service()

    try:
        compensation = Decimal(compensation_cad)

    except (InvalidOperation, ValueError):
        return {
            "success": False,
            "error_type": "InvalidCompensation",
            "error": (
                "Compensation must be a valid decimal amount."
            ),
        }

    try:
        result = service.close(
            complaint_id=complaint_id,
            compensation_cad=compensation,
            role=role,
            actor_id=actor_id,
        )

        return success(result)

    except ValueError as exc:
        return {
            "success": False,
            "error_type": "InvalidStatusOrRole",
            "error": str(exc),
        }

    except COMPLAINT_ERRORS as exc:
        return failure(exc)


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
    )