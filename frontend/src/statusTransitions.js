export const TRANSITIONS = {
  Analyst: {
    OPEN: ["UNDER_REVIEW"],
    UNDER_REVIEW: ["ESCALATED"],
  },

  Supervisor: {
    OPEN: ["UNDER_REVIEW"],
    UNDER_REVIEW: ["ESCALATED", "IN_PROGRESS"],
    ESCALATED: ["UNDER_REVIEW"],
  },
};

export function statusOptions(status, role) {
  return TRANSITIONS[role]?.[status] ?? [];
}