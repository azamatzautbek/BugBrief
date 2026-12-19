// All requests to the FastAPI backend are in this file,
// so App.jsx only deals with what is shown on the page.

// The backend address comes from frontend/.env (VITE_API_URL).
// If .env is missing, we use the default address of `uvicorn app.main:app`.
export const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// Turns an HTTP error from the backend into a message a person can understand.
function errorMessage(status, detail) {
  if (status === 422) {
    // FastAPI/Pydantic validation error: detail is a list like [{ type: 'string_too_short', ... }]
    const tooLong = Array.isArray(detail) && detail.some((d) => d.type === 'string_too_long')
    return tooLong
      ? 'The description is too long: maximum 5000 characters.'
      : 'The description is too short: please write at least 10 characters.'
  }
  if (status === 502) {
    // The backend could not get a valid answer from the AI model (see app/main.py).
    return `The AI could not analyze this report. Please try again in a minute.${detail ? ` (${detail})` : ''}`
  }
  if (status === 404) {
    return 'This report was not found.'
  }
  return `Server error ${status}.`
}

// Sends a request and throws an Error with a readable message if something goes wrong.
async function request(path, options) {
  let response
  try {
    response = await fetch(API_URL + path, options)
  } catch {
    // fetch() throws only when there is no answer at all (backend not started, wrong URL, CORS).
    throw new Error(`Cannot reach the backend at ${API_URL}. Is it running? (uvicorn app.main:app --reload)`)
  }
  if (!response.ok) {
    let detail = null
    try {
      detail = (await response.json()).detail
    } catch {
      // the error body was not JSON, keep detail = null
    }
    throw new Error(errorMessage(response.status, detail))
  }
  return response
}

// POST /api/analyze -> { id, analyzer, report, duplicates, created_at }
export async function analyzeBug(description) {
  const response = await request('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ description }),
  })
  return response.json()
}

// GET /api/reports -> [{ id, title, severity, analyzer, created_at }], newest first
export async function listReports() {
  const response = await request('/api/reports')
  return response.json()
}

// GET /api/reports/{id} -> { id, description, analyzer, created_at, report }
export async function getReport(id) {
  const response = await request(`/api/reports/${id}`)
  return response.json()
}

// GET /api/reports/{id}/markdown -> the ticket as Markdown text
export async function getMarkdown(id) {
  const response = await request(`/api/reports/${id}/markdown`)
  return response.text()
}
