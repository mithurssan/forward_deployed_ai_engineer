import { identityHeaders } from "./identity";

const API_BASE_URL = "/api";

export class ApiError extends Error {
  constructor(status, code, message, correlationId) {
    super(message);

    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.correlationId = correlationId;
  }
}

export async function apiCall(path, actor, options = {}) {
  if (!actor) {
    throw new Error("No employee identity selected");
  }

  const correlationId = crypto.randomUUID();

  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        ...identityHeaders(actor),
        "X-Correlation-Id": correlationId,
        ...(options.headers || {}),
      },
    });
  } catch {
    // Fetch failed without receiving an HTTP response.
    throw new ApiError(
      0,
      "DEPENDENCY_UNAVAILABLE",
      "The portal could not reach the API.",
      correlationId
    );
  }

  if (!response.ok) {
    let body = {};

    try {
      body = await response.json();
    } catch {
      // The server did not return JSON.
    }

    const knownCodes = [
      "FORBIDDEN_ROLE",
      "INVALID_TRANSITION",
      "NOT_FOUND",
      "SENSITIVE_CONTENT",
    ];

    const errorCode =
      body.code ||
      (knownCodes.includes(body.detail)
        ? body.detail
        : response.status === 403
          ? "FORBIDDEN_ROLE"
          : response.status === 404
            ? "NOT_FOUND"
            : [502, 503, 504].includes(response.status)
              ? "DEPENDENCY_UNAVAILABLE"
              : "API_ERROR");

    const message =
      body.message ||
      body.detail ||
      (errorCode === "DEPENDENCY_UNAVAILABLE"
        ? "The portal could not reach the API."
        : "The request failed.");

    throw new ApiError(
      response.status,
      errorCode,
      message,
      body.correlation_id || correlationId
    );
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}


export function getComplaints(actor) {
  return apiCall(
    "/complaints?limit=50&offset=0",
    actor
  );
}

export function getComplaint(actor, complaintId) {
  return apiCall(
    `/complaints/${encodeURIComponent(complaintId)}`,
    actor
  );
}

export function createCaseNote(actor, complaintId, note) {
  return apiCall(
    `/complaints/${encodeURIComponent(complaintId)}/notes`,
    actor,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(note),
    }
  );
}

export function changeComplaintStatus(
  actor,
  complaintId,
  status,
  reason
) {
  return apiCall(
    `/complaints/${encodeURIComponent(complaintId)}/status`,
    actor,
    {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        status,
        reason,
        role: actor.role,
        actor_id: actor.id,
      }),
    }
  );
}

export function runInvestigation(actor, complaintId) {
  return apiCall("/investigations/agent", actor, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      message: `Investigate complaint ${complaintId} and recommend the appropriate next action.`,
    }),
  });
}

export function getApprovalRequests(actor) {
  return apiCall("/approval-requests", actor);
}

export function getApprovalRequest(actor, reviewRequestId) {
  return apiCall(
    `/approval-requests/${encodeURIComponent(reviewRequestId)}`,
    actor
  );
}

export function submitApprovalDecision(
  actor,
  reviewRequestId,
  decision,
  reason,
  confirmed
) {
  return apiCall(
    `/approval-requests/${encodeURIComponent(reviewRequestId)}/decisions`,
    actor,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        decision,
        reason,
        confirmed,
      }),
    }
  );
}

export function getComplaintTimeline(actor, complaintId) {
  return apiCall(
    `/complaints/${encodeURIComponent(complaintId)}/timeline`,
    actor
  );
}