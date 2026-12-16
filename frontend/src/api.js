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

    throw new ApiError(
      response.status,
      body.code || "API_ERROR",
      body.message || body.detail || "The request failed.",
      body.correlation_id || correlationId
    );
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export function getApprovalRequests(actor) {
  return apiCall("/approval-requests", actor);
}

export function getComplaints(actor) {
  return apiCall(
    "/complaints?limit=50&offset=0",
    actor
  );
}