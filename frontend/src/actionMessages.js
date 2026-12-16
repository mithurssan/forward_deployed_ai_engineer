export function actionMessage(error) {
  const messages = {
    FORBIDDEN_ROLE:
      "You are not authorized to perform this action.",

    INVALID_TRANSITION:
      "This status change is not permitted. Refresh the complaint and review its current status.",

    NOT_FOUND:
      "The requested complaint could not be found.",

    SENSITIVE_CONTENT:
      "The submitted content cannot be saved. Review the information and remove sensitive content.",

    DEPENDENCY_UNAVAILABLE:
      "The result is unknown. Check the complaint before submitting another change.",
  };

  return (
    messages[error.code] ||
    error.message ||
    "The action could not be completed."
  );
}