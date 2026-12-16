import { useState } from "react";
import { createCaseNote } from "../api";
import { actionMessage } from "../actionMessages";

function CaseNoteForm({ actor, complaintId, onSaved }) {
    const [noteText, setNoteText] = useState("");
    const [references, setReferences] = useState("");
    const [errors, setErrors] = useState({});
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState("");

    async function handleSubmit(event) {
        event.preventDefault();

        const text = noteText.trim();

        const evidenceReferences = references
            .split(",")
            .map((ref) => ref.trim())
            .filter(Boolean);

        const problems = {};

        if (text.length < 10) {
            problems.noteText = "The note must contain at least 10 characters.";
        }

        if (evidenceReferences.length === 0) {
            problems.references = "Enter at least one evidence reference.";
        }

        if (Object.keys(problems).length > 0) {
            setErrors(problems);
            return;
        }

        setErrors({});
        setMessage("");
        setSaving(true);

        try {
            const result = await createCaseNote(actor, complaintId, {
                note_text: text,
                evidence_references: evidenceReferences,
            });

            if (!result.note_id || !result.audit_event_id) {
                setMessage(
                    "The request returned without confirmation. Check the complaint before trying again."
                );
                return;
            }

            setNoteText("");
            setReferences("");

            setMessage(
                `Note ${result.note_id} saved. Audit event ${result.audit_event_id}.`
            );

            onSaved?.();
        } catch (err) {
            const text = actionMessage(err);

            setMessage(
                `${text}${err.correlationId
                    ? ` Correlation ID: ${err.correlationId}`
                    : ""
                }`
            );
        } finally {
            setSaving(false);
        }
    }

    return (
        <section className="case-note-form">
            <h3>Add a case note</h3>

            <form onSubmit={handleSubmit} noValidate>
                <div>
                    <label htmlFor="note-text">Note</label>

                    <textarea
                        id="note-text"
                        value={noteText}
                        onChange={(event) => setNoteText(event.target.value)}
                        disabled={saving}
                    />

                    {errors.noteText && (
                        <p role="alert">{errors.noteText}</p>
                    )}
                </div>

                <div>
                    <label htmlFor="evidence-references">
                        Evidence references (comma-separated)
                    </label>

                    <input
                        id="evidence-references"
                        value={references}
                        onChange={(event) => setReferences(event.target.value)}
                        disabled={saving}
                    />

                    {errors.references && (
                        <p role="alert">{errors.references}</p>
                    )}
                </div>

                <button type="submit" disabled={saving}>
                    {saving ? "Saving..." : "Add note"}
                </button>
            </form>

            {message && (
                <div
                    role="status"
                    className={
                        message.startsWith("Note ")
                            ? "success-banner"
                            : "error-notice"
                    }
                >
                    {message}
                </div>
            )}
        </section>
    );
}

export default CaseNoteForm;