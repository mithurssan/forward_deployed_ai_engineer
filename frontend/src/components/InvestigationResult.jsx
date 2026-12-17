function InvestigationResult({ result }) {
  const recommendation = result.data?.recommendation;

  if (result.workflow_status === "awaiting_human_review") {
    return (
      <div className="notice">
        <h4>Awaiting human review</h4>
        <p>{result.message}</p>
        {result.approval_request?.review_request_id && (
          <p>
            Approval request: {result.approval_request.review_request_id}
          </p>
        )}
      </div>
    );
  }

  if (!recommendation) {
    return (
      <div className="investigation-result">
        <h4>Investigation response</h4>
        <p>{result.message}</p>
      </div>
    );
  }

  const action = recommendation.recommended_action;

  return (
    <div className="investigation-result">
      <h4>AI investigation recommendation</h4>

      <p>
        <strong>Complaint:</strong> {recommendation.complaint_id}
      </p>

      <p>
        <strong>Outcome:</strong> {recommendation.outcome}
      </p>

      <p>
        <strong>Proposed action:</strong> {action?.action}
      </p>

      <p>
        <strong>Reason:</strong> {action?.reason}
      </p>

      <h5>Investigation summary</h5>
      <p>{recommendation.summary}</p>

      <h5>Verified facts</h5>
      <ul>
        {recommendation.verified_facts?.map((fact, index) => (
          <li key={index}>{fact}</li>
        ))}
      </ul>

      <h5>Missing evidence</h5>
      <ul>
        {recommendation.missing_evidence?.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>

      <h5>Policy citations</h5>
      {recommendation.policy_citations?.length ? (
        <ul>
          {recommendation.policy_citations.map((citation) => (
            <li key={citation.chunk_id}>
              <strong>{citation.chunk_id}</strong>: {citation.title}
              {citation.heading && `, ${citation.heading}`}
              {citation.version && ` (Version ${citation.version})`}
              {citation.source && <p>Source: {citation.source}</p>}
            </li>
          ))}
        </ul>
      ) : (
        <p>NO_CITATIONS: No supporting policy citations available.</p>
      )}

      {recommendation.human_review_required && (
        <div className="notice">
          <strong>Human review required</strong>
          <p>{recommendation.human_review_reason}</p>
        </div>
      )}
    </div>
  );
}

export default InvestigationResult;