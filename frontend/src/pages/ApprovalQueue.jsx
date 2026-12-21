import { useEffect, useState } from "react";
import { getApprovalRequests } from "../api";

function ApprovalQueue({ actor }) {
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!actor || actor.role !== "Supervisor") {
      return;
    }

    let cancelled = false;

    async function loadApprovals() {
      setLoading(true);
      setError(null);

      try {
        const result = await getApprovalRequests(actor);

        if (cancelled) return;

        setRequests(result.items);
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

    loadApprovals();

    return () => {
      cancelled = true;
    };
  }, [actor]);

  if (!actor || actor.role !== "Supervisor") {
    return (
      <section role="alert">
        <h2>Access denied</h2>
        <p>Only Supervisors can view the Approval queue.</p>
      </section>
    );
  }

  if (loading) {
    return (
      <section>
        <h2>Approval queue</h2>
        <p role="status">Loading approval requests...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section>
        <h2>Approval queue</h2>

        <div className="error-notice" role="alert">
          <p>{error.message}</p>

          {error.correlationId && (
            <p>Correlation ID: {error.correlationId}</p>
          )}
        </div>
      </section>
    );
  }

  const sortedRequests = [...requests].sort(
    (a, b) =>
      new Date(a.requested_at) - new Date(b.requested_at)
  );

  return (
    <section>
      <h2>Approval queue</h2>

      <p>
        {sortedRequests.length} requests waiting,
        oldest first.
      </p>

      {sortedRequests.length === 0 ? (
        <p>No pending approval requests.</p>
      ) : (
        <div className="table-container">
          <table className="complaints-table">
            <thead>
              <tr>
                <th>Request</th>
                <th>Complaint</th>
                <th>Amount</th>
                <th>Level</th>
                <th>Approvals</th>
                <th>Requested</th>
              </tr>
            </thead>

            <tbody>
              {sortedRequests.map((request) => (
                <tr key={request.review_request_id}>
                  <td>
                    <a
                      href={`#/approvals/${request.review_request_id}`}
                    >
                      {request.review_request_id}
                    </a>
                  </td>

                  <td>
                    <a
                      href={`#/complaints/${request.complaint_id}`}
                    >
                      {request.complaint_id}
                    </a>
                  </td>

                  <td>
                    {request.amount_cad == null
                      ? "Not applicable"
                      : `CAD ${request.amount_cad}`}
                  </td>

                  <td>{request.approval_level}</td>

                  <td>
                    {request.current_approvals} of{" "}
                    {request.required_approvals}
                  </td>

                  <td>{request.requested_at}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default ApprovalQueue;