import { useState } from "react";
import { runInvestigation } from "../api";
import InvestigationResult from "./InvestigationResult";

function InvestigationPanel({ actor, complaintId }) {
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  async function handleInvestigation() {
    if (running) return;

    setRunning(true);
    setResult(null);
    setError(null);

    try {
      const response = await runInvestigation(
        actor,
        complaintId
      );

      setResult(response);
    } catch (err) {
      setError(err);
    } finally {
      setRunning(false);
    }
  }

  return (
    <section className="investigation-panel">
      <h3>Investigation</h3>

      <button
        type="button"
        onClick={handleInvestigation}
        disabled={running}
      >
        {running ? "Running..." : "Run Investigation"}
      </button>

      {running && (
        <p role="status">
          Running the investigation. Please wait...
        </p>
      )}

      {error && (
        <div className="error-notice" role="alert">
          <p>{error.message}</p>
          <p>
            The investigation outcome is unknown.
            Check the complaint before starting another run.
          </p>
          {error.correlationId && (
            <p>Correlation ID: {error.correlationId}</p>
          )}
        </div>
      )}
      {result && <InvestigationResult result={result} />}
    </section>
  );
}

export default InvestigationPanel;
