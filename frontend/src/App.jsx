import { useEffect, useState } from 'react'
import { analyzeBug, getMarkdown, getReport, listReports } from './api.js'
import ReportView from './ReportView.jsx'
import SavedReports from './SavedReports.jsx'
import './App.css'

const MAX_LENGTH = 5000 // the same limit as AnalyzeRequest in app/schemas.py

function App() {
  const [description, setDescription] = useState('') // text in the textarea
  const [current, setCurrent] = useState(null) // the report shown on the page, or null
  const [reports, setReports] = useState([]) // saved reports for the list on the right
  const [loading, setLoading] = useState(false) // true while we wait for the AI
  const [error, setError] = useState('') // error message for the user ('' = no error)
  const [copied, setCopied] = useState(false) // shows "Copied ✓" for 2 seconds

  // Load the saved reports once, when the page opens.
  useEffect(() => {
    listReports()
      .then(setReports)
      .catch((e) => setError(e.message))
  }, [])

  async function refreshReports() {
    try {
      setReports(await listReports())
    } catch (e) {
      setError(e.message)
    }
  }

  // "Generate Bug Report": send the text to POST /api/analyze and show the result.
  async function handleSubmit(event) {
    event.preventDefault() // a form submit would reload the page
    setLoading(true)
    setError('')
    setCopied(false)
    setCurrent(null)
    try {
      // The backend checks the length (10–5000 characters) and answers 422 if it is wrong.
      const data = await analyzeBug(description.trim())
      setCurrent({ ...data, description: description.trim() })
      refreshReports() // the new report was saved, so the list changed
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Click on a saved report (or on a possible duplicate): load it with GET /api/reports/{id}.
  async function openReport(id) {
    setError('')
    setCopied(false)
    try {
      const data = await getReport(id)
      // Duplicates are found only during a new analysis and are not saved.
      setCurrent({ ...data, duplicates: [] })
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (e) {
      setError(e.message)
    }
  }

  // "Copy as Markdown": the backend builds the Markdown, we put it into the clipboard.
  async function copyMarkdown() {
    try {
      const markdown = await getMarkdown(current.id)
      await navigator.clipboard.writeText(markdown)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (e) {
      setError(`Could not copy the report: ${e.message}`)
    }
  }

  return (
    <div className="container">
      <header>
        <h1>🐞 BugBrief</h1>
        <p>AI Bug Report Assistant</p>
      </header>

      <div className="layout">
        <main>
          <form className="card" onSubmit={handleSubmit}>
            <h2>Create a Bug Report</h2>
            <p className="hint">
              Describe the problem in your own words. The AI turns it into a structured ticket and
              tells you what information is missing.
            </p>

            <textarea
              placeholder="Example: When I click the login button, nothing happens..."
              value={description}
              maxLength={MAX_LENGTH}
              disabled={loading}
              onChange={(e) => setDescription(e.target.value)}
            />
            <div className="counter">
              {description.length} / {MAX_LENGTH}
            </div>

            <button className="primary" type="submit" disabled={loading || !description.trim()}>
              {loading ? 'Analyzing…' : 'Generate Bug Report'}
            </button>

            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
          </form>

          {loading && (
            <div className="card loading" aria-live="polite">
              <span className="spinner" />
              The AI is reading your report. Free models can take up to a minute.
            </div>
          )}

          {current && (
            <ReportView data={current} copied={copied} onCopy={copyMarkdown} onOpenReport={openReport} />
          )}
        </main>

        <SavedReports reports={reports} activeId={current?.id} disabled={loading} onOpen={openReport} />
      </div>

      <footer>
        <p>BugBrief © 2026 | AI-powered bug reporting</p>
      </footer>
    </div>
  )
}

export default App
