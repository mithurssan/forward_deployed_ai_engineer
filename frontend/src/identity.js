export function identityHeaders(actor) {
  if (!actor) {
    throw new Error("No employee identity selected");
  }

  return {
    "X-Actor-Id": actor.id,
    "X-Actor-Role": actor.role,
    "X-Actor-Type": actor.type,
  };
}