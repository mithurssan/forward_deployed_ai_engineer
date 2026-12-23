import { useEffect, useState } from "react";
import { getComplaint } from "../api";
import CaseNoteForm from "../components/CaseNoteForm";
import StatusChangeForm from "../components/StatusChangeForm";
import InvestigationPanel from "../components/InvestigationPanel";
import AuditTimeline from "../components/AuditTimeline";


function ComplaintDetails({ actor, complaintId }) {
    const [complaint, setComplaint] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [retryCount, setRetryCount] = useState(0);

    useEffect(() => {
        if (!actor) return;

        let cancelled = false;

        async function loadComplaint() {
            if (!complaint) {
                setLoading(true);
            }

            setError(null);

            try {
                const result = await getComplaint(actor, complaintId);

                if (!cancelled) {
                    setComplaint(result);
                }
            } catch (err) {
                if (!cancelled) {
                    setError(err);
                }
            } finally {
                if (!cancelled) {
                    setLoading(false);
                }
            }
        }

        loadComplaint();

        return () => {
            cancelled = true;
        };
    }, [actor, complaintId, retryCount]);

    if (!actor) return null;

    if (loading) {
        return (
            <section aria-busy="true">
                <h2>Complaint {complaintId}</h2>
                <p role="status">Loading complaint...</p>
                <p>UI-01 · Loading complaint</p>
            </section>
        );
    }

    if (error) {
        const isOutage =
            error.code === "DEPENDENCY_UNAVAILABLE";

        const canRetry = isOutage && retryCount === 0;

        return (
            <section>
                <h2>Complaint {complaintId}</h2>

                <p>UI-09 · Complaint unavailable</p>

                <div role="alert" className="error-notice">
                    <p>{error.message}</p>

                    {error.correlationId && (
                        <p>
                            Correlation ID: {error.correlationId}
                        </p>
                    )}
                </div>

                {canRetry && (
                    <button
                        type="button"
                        onClick={() => setRetryCount(1)}
                    >
                        Try again
                    </button>
                )}

                {isOutage && retryCount > 0 && (
                    <p>
                        The API is still unavailable.
                        Please contact support or try again later.
                    </p>
                )}

                <p>
                    <a href="#/queue">Back to Work queue</a>
                </p>
            </section>
        );
    }

    if (!complaint) return null;

    const isClosed = complaint.status === "CLOSED";

    return (
        <section>
            <p>
                <a href="#/queue">← Back to Work queue</a>
            </p>

            <h2>Complaint {complaint.complaint_id}</h2>

            <p>
                <strong>Status:</strong> {complaint.status}
            </p>

            {isClosed && (
                <div className="notice">
                    <strong>Closed is final: no status change and no reopen.</strong>
                    <p>This complaint is read-only.</p>
                </div>
            )}

            <h3>Facts</h3>

            <table className="complaints-table">
                <thead>
                    <tr>
                        <th>Fact</th>
                        <th>Value</th>
                        <th>Source</th>
                        <th>As of (UTC)</th>
                    </tr>
                </thead>

                <tbody>
                    {[
                        ["Complaint ID", complaint.complaint_id],
                        ["Customer", complaint.customer_id],
                        ["Account", complaint.account_id],
                        ["Category", complaint.category],
                        ["Priority", complaint.priority],
                        ["Status", complaint.status],
                        ["Received", complaint.received_at],
                    ].map(([label, value]) => (
                        <tr key={label}>
                            <td>{label}</td>
                            <td>{value ?? "Not available"}</td>
                            <td>complaints</td>
                            <td>{complaint.received_at ?? "Not available"}</td>
                        </tr>
                    ))}
                </tbody>
            </table>

            <h3>Status history</h3>

            {complaint.history?.length ? (
                <table className="complaints-table">
                    <thead>
                        <tr>
                            <th>From</th>
                            <th>To</th>
                            <th>When (UTC)</th>
                            <th>By</th>
                            <th>Source</th>
                        </tr>
                    </thead>

                    <tbody>
                        {complaint.history.map((item) => (
                            <tr key={item.history_id}>
                                <td>{item.old_status || "(new complaint)"}</td>
                                <td>{item.new_status}</td>
                                <td>{item.changed_at}</td>
                                <td>{item.changed_by}</td>
                                <td>History {item.history_id}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            ) : (
                <p>No status history available.</p>
            )}
            {!isClosed && (
                <InvestigationPanel
                    actor={actor}
                    complaintId={complaintId}
                />
            )}
            <AuditTimeline
                actor={actor}
                complaintId={complaintId}
            />
            {!isClosed && (
                <section>
                    <h3>Case actions</h3>

                    <div className="case-actions">
                        <CaseNoteForm
                            actor={actor}
                            complaintId={complaintId}
                            onSaved={refreshComplaint}
                        />

                        <StatusChangeForm
                            actor={actor}
                            complaint={complaint}
                            onChanged={refreshComplaint}
                        />
                    </div>
                </section>
            )}
            <p>
                {isClosed ? "UI-10 · Closed complaint" : "UI-02 · Complaint loaded"}
            </p>
        </section>
    );

    async function refreshComplaint() {
        const updated = await getComplaint(actor, complaintId);
        setComplaint(updated);
        return updated;
    }
}



export default ComplaintDetails;