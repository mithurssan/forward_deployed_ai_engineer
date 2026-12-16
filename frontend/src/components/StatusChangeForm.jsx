import { useState } from "react";

import { changeComplaintStatus } from "../api";
import { statusOptions } from "../statusTransitions";
import { actionMessage } from "../actionMessages";

function StatusChangeForm({
    actor,
    complaint,
    onChanged,
}) {
    const [targetStatus, setTargetStatus] = useState("");
    const [reason, setReason] = useState("");
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [saving, setSaving] = useState(false);

    const options = statusOptions(
        complaint.status,
        actor.role
    );

    async function handleSubmit(event) {
        event.preventDefault();

        setError("");
        setMessage("");

        if (!options.includes(targetStatus)) {
            setError("Select an allowed status.");
            return;
        }

        if (!reason.trim()) {
            setError("Enter a reason for the status change.");
            return;
        }

        setSaving(true);

        try {
            let result;

            // First: submit the status change.
            try {
                result = await changeComplaintStatus(
                    actor,
                    complaint.complaint_id,
                    targetStatus,
                    reason.trim()
                );
            } catch (err) {
                setMessage(
                    err.code === "DEPENDENCY_UNAVAILABLE"
                        ? "The result is unknown. Check the complaint before submitting another change."
                        : `${actionMessage(err)} ${err.correlationId
                            ? `Correlation ID: ${err.correlationId}`
                            : ""
                        }`
                );

                return;
            }

            // The PATCH returned, but we still need confirmation.
            if (!result.audit_event_id) {
                setMessage(
                    "The change could not be confirmed. Check the complaint before trying again."
                );
                return;
            }

            // Second: retrieve the updated complaint.
            let updatedComplaint;

            try {
                updatedComplaint = await onChanged();
            } catch {
                setMessage(
                    "The status change was acknowledged, but the updated complaint could not be retrieved. Check the complaint before submitting another change."
                );
                return;
            }

            if (updatedComplaint.status !== targetStatus) {
                setMessage(
                    "The updated status does not match the requested change. Please review the complaint."
                );
                return;
            }

            setMessage(
                `Status changed from ${result.previous_status} ` +
                `to ${result.status}. Audit event ${result.audit_event_id}.`
            );

            setTargetStatus("");
            setReason("");

        } finally {
            setSaving(false);
        }
    }

    if (complaint.status === "CLOSED") {
        return null;
    }

    return (
        <section className="status-change-form">
            <h3>Change status</h3>

            {options.length === 0 ? (
                <p>No status changes are available for your role.</p>
            ) : (
                <form onSubmit={handleSubmit} noValidate>
                    <div>
                        <label htmlFor="target-status">
                            New status
                        </label>

                        <select
                            id="target-status"
                            value={targetStatus}
                            onChange={(event) =>
                                setTargetStatus(event.target.value)
                            }
                            disabled={saving}
                        >
                            <option value="">Choose...</option>

                            {options.map((status) => (
                                <option key={status} value={status}>
                                    {status.replaceAll("_", " ")}
                                </option>
                            ))}
                        </select>
                    </div>

                    <div>
                        <label htmlFor="status-reason">
                            Reason
                        </label>

                        <textarea
                            id="status-reason"
                            value={reason}
                            onChange={(event) =>
                                setReason(event.target.value)
                            }
                            disabled={saving}
                        />
                    </div>

                    {error && <p role="alert">{error}</p>}

                    <button type="submit" disabled={saving}>
                        {saving ? "Changing..." : "Change status"}
                    </button>
                </form>
            )}

            {message && (
                <div
                    role="status"
                    className={message.startsWith("Status changed")
                        ? "success-banner"
                        : "error-notice"}
                >
                    {message}
                </div>
            )}
        </section>
    );
}

export default StatusChangeForm;