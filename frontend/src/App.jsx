import { useEffect, useState } from "react";
import { getApprovalRequests } from "./api";
import { config } from "./config";
import WorkQueue from "./pages/WorkQueue";
import ComplaintDetails from "./pages/ComplaintDetails";
import ApprovalQueue from "./pages/ApprovalQueue";
import ApprovalDetails from "./pages/ApprovalDetails";
import "./index.css";

const employees = [
  {
    id: "EMP001",
    role: "Analyst",
    type: "human",
  },
  {
    id: "EMP009",
    role: "Supervisor",
    type: "human",
  },
  {
    id: "EMP011",
    role: "Supervisor",
    type: "human",
  },
];

function App() {
  const [actor, setActor] = useState(null);
  const [route, setRoute] = useState(
    window.location.hash || "#/queue"
  );
  const complaintMatch = route.match(/^#\/complaints\/([^/]+)$/);
  const approvalMatch = route.match(/^#\/approvals\/([^/]+)$/);

  function handleIdentityChange(event) {
    const employee = employees.find(
      (employee) => employee.id === event.target.value
    );

    setActor(employee || null);
  }

  useEffect(() => {
    function handleHashChange() {
      setRoute(window.location.hash || "#/queue");
    }

    window.addEventListener("hashchange", handleHashChange);

    return () => {
      window.removeEventListener("hashchange", handleHashChange);
    };
  }, []);


  return (
    <div className="app">
      <header className="app-header">
        <h1>Complaints Portal</h1>
        {config.devIdentity ? (
          <div className="identity-controls">
            <label htmlFor="employee-select">Calling as</label>

            <select
              id="employee-select"
              value={actor?.id || ""}
              onChange={handleIdentityChange}
            >
              <option value="">Choose who you are</option>

              {employees.map((employee) => (
                <option key={employee.id} value={employee.id}>
                  {employee.id} - {employee.role}
                </option>
              ))}
            </select>

            <span className="dev-badge">DEV IDENTITY</span>
          </div>
        ) : (
          <span>Not signed in</span>
        )}
      </header>
      {config.devIdentity && actor && (
        <nav className="app-navigation" aria-label="Main navigation">
          <a href="#/queue">Work queue</a>

          {actor.role === "Supervisor" && (
            <a href="#/approvals">Approval queue</a>
          )}
        </nav>
      )}
      <main className="app-main">
        {!config.devIdentity ? (
          <section>
            <h2>Not signed in</h2>
            <p>
              No employee identity is available.
            </p>
          </section>
        ) : !actor ? (
          <section>
            <h2>Choose who you are</h2>
            <p>Select an employee identity to access the portal.</p>
            <p>No API calls have been made.</p>
          </section>
        ) : approvalMatch ? (
          <ApprovalDetails
            key={`${actor.id}-${approvalMatch[1]}`}
            actor={actor}
            reviewRequestId={decodeURIComponent(approvalMatch[1])}
          />
        ) : route === "#/approvals" ? (
          actor.role === "Supervisor" ? (
            <ApprovalQueue actor={actor} />
          ) : (
            <section role="alert">
              <h2>Access denied</h2>
              <p>
                You do not have permission to access the approval queue.
              </p>
              <a href="#/queue">Return to Work queue</a>
            </section>
          )) : complaintMatch ? (
            <ComplaintDetails
              key={`${actor.id}-${complaintMatch[1]}`}
              actor={actor}
              complaintId={decodeURIComponent(complaintMatch[1])}
            />
          ) : (
          <WorkQueue actor={actor} />
        )}
      </main>

    </div>
  );

  async function testApprovalAccess() {
    if (!actor) {
      return;
    }

    try {
      const result = await getApprovalRequests(actor);

      console.log("Approval requests:", result);
    } catch (error) {
      console.error("Approval request failed:", error.message);
    }
  }

}

export default App;