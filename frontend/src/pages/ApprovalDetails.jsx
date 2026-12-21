import { useEffect, useState } from "react";
import { getApprovalRequest } from "../api";
import ApprovalDecisionForm from "../components/ApprovalDecisionForm";

function ApprovalDetails({ actor, reviewRequestId }) {
    const [approval, setApproval] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [confirmation, setConfirmation] = useState("");

    async function refreshApproval() {
        const updated = await getApprovalRequest(
            actor,
            reviewRequestId
        );

        setApproval(updated);

        return updated;
    }

    useEffect(() => {
        if (!actor) return;

        let cancelled = false;

        async function loadApproval() {
            setLoading(true);
            setError(null);

            try {
                const result = await getApprovalRequest(
                    actor,
                    reviewRequestId
                );

                if (!cancelled) {
                    setApproval(result);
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

        loadApproval();

        return () => {
            cancelled = true;
        };
    }, [actor, reviewRequestId]);

    if (loading) {
        return <p role="status">Loading approval request...</p>;
    }

    if (error) {
        return (
            <section>
                <h2>Approval request</h2>

                <div className="error-notice" role="alert">
                    <p>{error.message}</p>
                    {error.correlationId && (
                        <p>Correlation ID: {error.correlationId}</p>
                    )}
                </div>

                <a href="#/approvals">Back to Approval queue</a>
            </section>
        );
    }

    if (!approval) return null;

    const alreadyDecided = approval.decisions?.some(
        (decision) => decision.performed_by === actor.id
    ) ?? false;

    const evidence = approval.evidence || {};

    const recommendation = evidence.recommendation;

    const automatedReview = evidence.automated_review;

    return (
        <section>
            <p>
                <a href="#/approvals">← Back to Approval queue</a>
            </p>

            <h2>Approval request {approval.review_request_id}</h2>

            <p>
                <strong>Status:</strong> {approval.status}
            </p>

            <p>
                <strong>Complaint:</strong>{" "}
                <a href={`#/complaints/${approval.complaint_id}`}>
                    {approval.complaint_id}
                </a>
            </p>

            <p>
                <strong>Review type:</strong> {approval.proposed_action}
            </p>

            <p>
                <strong>Approval level:</strong> {approval.approval_level}
            </p>

            <p>
                <strong>Required approvals:</strong>{" "}
                {approval.required_approvals}
            </p>

            {recommendation && (
                <div className="investigation-result">
                    <h3>AI recommendation</h3>

                    <p>
                        <strong>Summary:</strong> {recommendation.summary}
                    </p>

                    <p>
                        <strong>Outcome:</strong> {recommendation.outcome}
                    </p>

                    <p>
                        <strong>Proposed action:</strong>{" "}
                        {recommendation.recommended_action?.action}
                    </p>

                    <p>
                        <strong>Reason:</strong>{" "}
                        {recommendation.recommended_action?.reason}
                    </p>

                    <h3>Verified facts</h3>

                    <ul>
                        {recommendation.verified_facts?.map((fact, index) => (
                            <li key={index}>{fact}</li>
                        ))}
                    </ul>

                    <h3>Missing evidence</h3>

                    <ul>
                        {recommendation.missing_evidence?.map((item, index) => (
                            <li key={index}>{item}</li>
                        ))}
                    </ul>

                    <h3>Policy citations</h3>

                    {recommendation.policy_citations?.length ? (
                        <ul>
                            {recommendation.policy_citations.map((citation) => (
                                <li key={citation.chunk_id}>
                                    <strong>{citation.chunk_id}</strong>
                                    {" "}{citation.title}
                                    {citation.heading && `, ${citation.heading}`}
                                    {citation.version && ` (v${citation.version})`}
                                    {citation.source && (
                                        <p>Source: {citation.source}</p>
                                    )}
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p>NO_CITATIONS: No policy citations available.</p>
                    )}
                </div>
            )}

            {automatedReview && (
                <div className="investigation-result">
                    <h3>Automated review</h3>

                    <p>
                        <strong>Decision:</strong> {automatedReview.decision}
                    </p>

                    <p>{automatedReview.summary}</p>
                </div>
            )}

            {confirmation && (
                <div className="success-banner" role="status">
                    {confirmation}
                </div>
            )}

            {actor.role === "Supervisor" &&
                approval.status === "PENDING" &&
                !alreadyDecided && (
                    <ApprovalDecisionForm
                        actor={actor}
                        approval={approval}
                        onDecided={async (result) => {
                            setConfirmation(
                                `Decision ${result.decision} recorded. ` +
                                `Audit event ${result.audit_event_id}.`
                            );

                            await refreshApproval();
                        }}
                    />
                )}
            {actor.role === "Supervisor" &&
                approval.status === "PENDING" &&
                alreadyDecided && (
                    <div className="notice">
                        You have already decided this request.
                        A different Supervisor must provide the next approval.
                    </div>
                )}

            <h3>Previous decisions</h3>

            {approval.decisions?.length ? (
                <table className="complaints-table">
                    <thead>
                        <tr>
                            <th>Supervisor</th>
                            <th>Decision</th>
                            <th>Reason</th>
                            <th>Date</th>
                            <th>Audit ID</th>
                        </tr>
                    </thead>

                    <tbody>
                        {approval.decisions.map((decision) => (
                            <tr key={decision.decision_id}>
                                <td>{decision.performed_by}</td>
                                <td>{decision.decision}</td>
                                <td>{decision.decision_reason}</td>
                                <td>{decision.decision_date}</td>
                                <td>
                                    {decision.audit_id == null
                                        ? "Not available"
                                        : `AUD-${String(decision.audit_id).padStart(6, "0")}`}
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            ) : (
                <p>No decisions recorded yet.</p>
            )}
        </section>
    );
}

export default ApprovalDetails;