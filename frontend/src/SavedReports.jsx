import { SeverityBadge } from './ReportView.jsx'

// The backend saves time in UTC, but SQLite drops the time zone, so the API sends
// "2026-12-19T20:26:00" without "Z". Without the "Z" the browser would read it as local
// time (5 hours wrong in Almaty), so we add it before converting to the local time.
function formatDate(value) {
  const hasZone = /(Z|[+-]\d\d:\d\d)$/.test(value)
  return new Date(hasZone ? value : value + 'Z').toLocaleString()
}

// The list of saved reports (GET /api/reports). Clicking one opens it.
function SavedReports({ reports, activeId, disabled, onOpen }) {
  return (
    <aside className="card saved">
      <h2>Saved reports</h2>
      {reports.length === 0 ? (
        <p className="muted">No reports yet. Analyze a bug and it will appear here.</p>
      ) : (
        <ul>
          {reports.map((r) => (
            <li key={r.id}>
              <button
                type="button"
                className={r.id === activeId ? 'saved-item active' : 'saved-item'}
                disabled={disabled}
                onClick={() => onOpen(r.id)}
              >
                <span className="saved-top">
                  <span className="bug-id">BUG-{r.id}</span>
                  <SeverityBadge severity={r.severity} />
                </span>
                <span className="saved-title">{r.title}</span>
                <span className="saved-meta">
                  {formatDate(r.created_at)} · {r.analyzer}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  )
}

export default SavedReports
