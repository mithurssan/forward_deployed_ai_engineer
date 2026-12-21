import { useState } from "react";

import { submitApprovalDecision } from "../api";
import { actionMessage } from "../actionMessages";

function ApprovalDecisionForm({
    actor,
    approval,
    onDecided,
}) {
    const [decision, setDecision] = useState("");
    const [reason, setReason] = useState("");
    const [confirmed, setConfirmed] = useState(false);

    const [errors, setErrors] = useState({});
    const [submitting, setSubmitting] = useState(false);
    const [message, setMessage] = useState("");
    const [success, setSuccess] = useState(false);

    async function handleSubmit(event) {
        event.preventDefault();

        const problems = {};
        const trimmedReason = reason.trim();

        if (!decision) {
            problems.decision = "Choose Approve or Reject.";
        }

        if (
            trimmedReason.length < 10 ||
            trimmedReason.length > 1000
        ) {
            problems.reason =
                "Reason must contain 10 to 1000 characters.";
        }

        if (!confirmed) {
            problems.confirmed =
                "Confirm that you have reviewed the evidence.";
        }

        setErrors(problems);

        if (Object.keys(problems).length > 0) {
            return;
        }

        setSubmitting(true);
        setMessage("");

        try {
            const result = await submitApprovalDecision(
                actor,
                approval.review_request_id,
                decision,
                trimmedReason,
                confirmed
            );

            if (!result.audit_event_id) {
                setMessage(
                    "The decision could not be confirmed. Check the request before submitting again."
                );
                return;
            }

            setSuccess(true);

            setMessage(
                `Decision ${result.decision} recorded. ` +
                `Audit event ${result.audit_event_id}.`
            );

            await onDecided?.(result);

        } catch (err) {
            setSuccess(false);

            setMessage(
                err.code === "DEPENDENCY_UNAVAILABLE"
                    ? "The decision outcome is unknown. Check the approval request before submitting again."
                    : `${actionMessage(err)} ${err.correlationId
                        ? `Correlation ID: ${err.correlationId}`
                        : ""
                    }`
            );
        } finally {
            setSubmitting(false);
        }
    }

    return (
        <section className="approval-decision-form">
            <h3>Decision</h3>

            <form onSubmit={handleSubmit} noValidate>
                <fieldset disabled={submitting || success}>
                    <legend>Decision</legend>

                    <label>
                        <input
                            type="radio"
                            name="approval-decision"
                            value="approve"
                            checked={decision === "approve"}
                            onChange={(event) =>
                                setDecision(event.target.value)
                            }
                        />
                        Approve
                    </label>

                    <label>
                        <input
                            type="radio"
                            name="approval-decision"
                            value="reject"
                            checked={decision === "reject"}
                            onChange={(event) =>
                                setDecision(event.target.value)
                            }
                        />
                        Reject
                    </label>
                </fieldset>

                {errors.decision && (
                    <p role="alert">{errors.decision}</p>
                )}

                <div>
                    <label htmlFor="decision-reason">
                        Reason (10 to 1000 characters)
                    </label>

                    <textarea
                        id="decision-reason"
                        value={reason}
                        onChange={(event) =>
                            setReason(event.target.value)
                        }
                        disabled={submitting || success}
                    />

                    {errors.reason && (
                        <p role="alert">{errors.reason}</p>
                    )}
                </div>

                <div>
                    <label>
                        <input
                            type="checkbox"
                            checked={confirmed}
                            onChange={(event) =>
                                setConfirmed(event.target.checked)
                            }
                            disabled={submitting || success}
                        />
                        I have reviewed the evidence and am making
                        this decision myself.
                    </label>

                    {errors.confirmed && (
                        <p role="alert">{errors.confirmed}</p>
                    )}
                </div>

                <button
                    type="submit"
                    disabled={submitting || success}
                >
                    {submitting ? "Submitting..." : "Decide"}
                </button>
            </form>

            {message && (
                <div
                    role="status"
                    className={
                        success ? "success-banner" : "error-notice"
                    }
                >
                    {message}
                </div>
            )}
        </section>
    );
}

export default ApprovalDecisionForm;