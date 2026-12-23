import { useEffect, useState } from "react";
import { getComplaintTimeline } from "../api";

function AuditTimeline({ actor, complaintId }) {
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!actor) return;

    let cancelled = false;

    async function loadTimeline() {
      setLoading(true);
      setError(null);

      try {
        const result = await getComplaintTimeline(
          actor,
          complaintId
        );

        if (!cancelled) {
          setEntries(result.items);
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

    loadTimeline();

    return () => {
      cancelled = true;
    };
  }, [actor, complaintId]);

  if (loading) {
    return <p role="status">Loading audit timeline...</p>;
  }

  if (error) {
    return (
      <div className="error-notice" role="alert">
        <p>{error.message}</p>
      </div>
    );
  }

  return (
    <section className="audit-timeline">
      <h3>Audit timeline</h3>

      {entries.length === 0 ? (
        <p>No audit events available.</p>
      ) : (
        <ol className="timeline-list">
          {entries.map((entry, index) => (
            <li
              key={`${entry.event_type}-${entry.source_id}-${index}`}
              className={
                entry.event_type.startsWith("APPROVAL")
                  ? "approval-event"
                  : ""
              }
            >
              <div className="timeline-entry">
                <p>
                  <strong>{entry.description}</strong>
                </p>

                <p>
                  <strong>When:</strong>{" "}
                  {entry.occurred_at || "Unknown"}
                </p>

                <p>
                  <strong>By:</strong>{" "}
                  {entry.performed_by || "Not recorded"}
                </p>

                <p>
                  <strong>Source:</strong>{" "}
                  {entry.source_id}
                </p>

                {entry.details && (
                  <p>
                    <strong>Details:</strong>{" "}
                    {entry.details}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

export default AuditTimeline;