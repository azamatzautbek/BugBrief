// Shows one structured bug report that came from the backend.

// Readable names for the six fields a good bug report needs.
// The keys are the same as in missing_info (app/schemas.py, REQUIRED_FIELDS).
const FIELD_LABELS = {
  steps_to_reproduce: 'Steps to reproduce',
  expected_result: 'Expected result',
  actual_result: 'Actual result',
  environment: 'Environment',
  frequency: 'Frequency',
  error_details: 'Error details',
}

// Coloured label: critical / high / medium / low. The colours are in App.css (.badge-critical ...).
export function SeverityBadge({ severity }) {
  return <span className={`badge badge-${severity}`}>{severity}</span>
}

// One text field of the report. The backend sends null when the reporter did not give it.
function Field({ label, value }) {
  return (
    <div className="field">
      <h4>{label}</h4>
      {value ? <p>{value}</p> : <p className="not-provided">not provided</p>}
    </div>
  )
}

function ReportView({ data, copied, onCopy, onOpenReport }) {
  const r = data.report

  return (
    <section className="card report">
      <div className="report-head">
        <span className="bug-id">BUG-{data.id}</span>
        <SeverityBadge severity={r.severity} />
      </div>
      <h2>{r.title}</h2>
      <p className="severity-reason">
        <b>Why {r.severity}:</b> {r.severity_reason}
      </p>

      {/* Only a new analysis has duplicates: the backend compares the text with saved reports. */}
      {data.duplicates.length > 0 && (
        <div className="duplicate-warning" role="status">
          <b>⚠ Possible duplicate</b>
          <ul>
            {data.duplicates.map((d) => (
              <li key={d.id}>
                <button type="button" className="link" onClick={() => onOpenReport(d.id)}>
                  BUG-{d.id} “{d.title}”
                </button>{' '}
                — {Math.round(d.similarity * 100)}% similar
              </li>
            ))}
          </ul>
        </div>
      )}

      <h3>Summary</h3>
      <p>{r.summary}</p>

      <h3>Steps to reproduce</h3>
      {r.steps_to_reproduce.length > 0 ? (
        <ol>
          {r.steps_to_reproduce.map((step, i) => (
            <li key={i}>{step}</li>
          ))}
        </ol>
      ) : (
        <p className="not-provided">not provided</p>
      )}

      <div className="fields">
        <Field label="Expected result" value={r.expected_result} />
        <Field label="Actual result" value={r.actual_result} />
        <Field label="Environment" value={r.environment} />
        <Field label="Frequency" value={r.frequency} />
        <Field label="Error details" value={r.error_details} />
      </div>

      <h3>Missing information</h3>
      {r.missing_info.length > 0 ? (
        <div className="chips">
          {r.missing_info.map((field) => (
            <span key={field} className="chip">
              {FIELD_LABELS[field] || field}
            </span>
          ))}
        </div>
      ) : (
        <p className="complete">Nothing is missing, the report is complete.</p>
      )}

      <h3>Questions for the reporter</h3>
      {r.follow_up_questions.length > 0 ? (
        <ul className="questions">
          {r.follow_up_questions.map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">No questions.</p>
      )}

      {data.description && (
        <details className="original">
          <summary>Original description</summary>
          <p>{data.description}</p>
        </details>
      )}

      <div className="report-actions">
        <button type="button" className="secondary" onClick={onCopy}>
          {copied ? 'Copied ✓' : 'Copy as Markdown'}
        </button>
        <span className="muted">analyzed by: {data.analyzer}</span>
      </div>
    </section>
  )
}

export default ReportView
