import { useEffect, useState } from "react";
import { getComplaints } from "../api";

function WorkQueue({ actor }) {
  const [complaints, setComplaints] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!actor) return;

    let cancelled = false;

    async function loadComplaints() {
      setLoading(true);
      setError(null);

      try {
        const result = await getComplaints(actor);

        if (cancelled) return;

        setComplaints(result.items);
        setTotal(result.total);
      } catch (err) {
        if (cancelled) return;

        setError(err);
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadComplaints();

    return () => {
      cancelled = true;
    };
  }, [actor]);

  if (!actor) return null;

  if (loading) {
    return (
      <section>
        <h2>Work queue</h2>
        <p role="status">Loading complaints...</p>
      </section>
    );
  }

  if (error) {
    return (
      <section>
        <h2>Work queue</h2>

        <p role="alert">
          {error.message}
        </p>

        {error.correlationId && (
          <p>
            Correlation ID: {error.correlationId}
          </p>
        )}
      </section>
    );
  }

  return (
    <section>
      <h2>Work queue</h2>

      <p>
        Showing {complaints.length} of {total} complaints,
        newest first.
      </p>

      {complaints.length === 0 ? (
        <p>No complaints found.</p>
      ) : (
        <div className="table-container">
          <table className="complaints-table">
            <thead>
              <tr>
                <th>Complaint ID</th>
                <th>Received</th>
                <th>Status</th>
                <th>Category</th>
                <th>Account</th>
              </tr>
            </thead>

            <tbody>
              {complaints.map((complaint) => (
                <tr key={complaint.complaint_id}>
                  <td>
                    <a
                      href={`#/complaints/${complaint.complaint_id}`}
                    >
                      {complaint.complaint_id}
                    </a>
                  </td>

                  <td>
                    {complaint.received_at
                      ? new Date(
                          complaint.received_at
                        ).toLocaleString()
                      : "Unknown"}
                  </td>

                  <td>{complaint.status}</td>

                  <td>{complaint.category}</td>

                  <td>{complaint.account_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default WorkQueue;