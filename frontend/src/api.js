import { identityHeaders } from "./identity";

const API_BASE_URL = "/api";

export async function getApprovalRequests(actor) {
  const response = await fetch(
    `${API_BASE_URL}/approval-requests`,
    {
      method: "GET",
      headers: identityHeaders(actor),
    }
  );

  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }

  return response.json();
}