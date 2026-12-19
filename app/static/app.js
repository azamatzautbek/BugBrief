const $ = (id) => document.getElementById(id);
const FIELD_LABELS = {
  steps_to_reproduce: "Steps to reproduce", expected_result: "Expected result", actual_result: "Actual result",
  environment: "Environment", frequency: "Frequency", error_details: "Error details",
};
let currentId = null;

function setText(id, value) {
  const el = $(id);
  if (value) { el.textContent = value; el.classList.remove("missing-val"); }
  else { el.textContent = "not provided"; el.classList.add("missing-val"); }
}

function renderList(id, items, empty) {
  const el = $(id);
  el.innerHTML = "";
  if (!items.length) { const li = document.createElement("li"); li.textContent = empty; li.className = "missing-val"; el.appendChild(li); return; }
  for (const it of items) { const li = document.createElement("li"); li.textContent = it; el.appendChild(li); }
}

function render(data) {
  const r = data.report;
  currentId = data.id;
  $("r-title").textContent = `BUG-${data.id}: ${r.title}`;
  $("r-sev").textContent = r.severity;
  $("r-sev").className = `sev ${r.severity}`;
  $("r-sev-reason").textContent = r.severity_reason;
  setText("r-summary", r.summary);
  renderList("r-steps", r.steps_to_reproduce, "not provided");
  setText("r-expected", r.expected_result);
  setText("r-actual", r.actual_result);
  setText("r-env", r.environment);
  setText("r-freq", r.frequency);
  setText("r-err", r.error_details);
  renderList("r-missing", r.missing_info.map((f) => FIELD_LABELS[f] || f), "nothing — report is complete ✅");
  renderList("r-questions", r.follow_up_questions, "no questions");
  const dup = $("dup-box");
  if (data.duplicates && data.duplicates.length) {
    dup.innerHTML = "<b>Possible duplicate:</b> " + data.duplicates
      .map((d) => `BUG-${d.id} “${escapeHtml(d.title)}” (${Math.round(d.similarity * 100)}% similar)`).join(", ");
    dup.classList.remove("hidden");
  } else dup.classList.add("hidden");
  $("result").classList.remove("hidden");
}

function escapeHtml(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }

async function analyze() {
  const description = $("description").value.trim();
  $("error").classList.add("hidden");
  if (description.length < 10) { showError("Please write at least 10 characters."); return; }
  const btn = $("analyze-btn");
  btn.disabled = true; btn.textContent = "Analyzing…";
  try {
    const res = await fetch("/api/analyze", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ description }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
    render(data);
    loadHistory();
  } catch (e) { showError("Error: " + e.message); }
  finally { btn.disabled = false; btn.textContent = "Generate report"; }
}

function showError(msg) { $("error").textContent = msg; $("error").classList.remove("hidden"); }

async function loadHistory() {
  const rows = await (await fetch("/api/reports")).json();
  const tbody = document.querySelector("#history tbody");
  tbody.innerHTML = "";
  for (const r of rows) {
    const tr = document.createElement("tr");
    tr.className = "clickable";
    tr.innerHTML = `<td>${r.id}</td><td>${escapeHtml(r.title)}</td><td><span class="sev ${r.severity}">${r.severity}</span></td><td>${r.analyzer}</td>`;
    tr.onclick = async () => {
      const d = await (await fetch(`/api/reports/${r.id}`)).json();
      render({ id: d.id, report: d.report, duplicates: [] });
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    tbody.appendChild(tr);
  }
}

async function copyMarkdown() {
  if (!currentId) return;
  const md = await (await fetch(`/api/reports/${currentId}/markdown`)).text();
  try { await navigator.clipboard.writeText(md); } catch (_) {}
  $("copied").classList.remove("hidden");
  setTimeout(() => $("copied").classList.add("hidden"), 1500);
}

$("analyze-btn").onclick = analyze;
$("md-btn").onclick = copyMarkdown;
$("examples").onchange = (e) => { if (e.target.value) $("description").value = e.target.value; };
fetch("/api/health").then((r) => r.json()).then((h) => { $("analyzer-badge").textContent = "analyzer: " + h.analyzer; });
loadHistory();
