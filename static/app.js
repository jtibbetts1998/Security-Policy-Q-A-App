const state = {
  route: "dashboard",
  mode: "organization",
  selectedFiles: [],
  config: null,
  dashboard: null,
};

const routeMeta = {
  dashboard: ["Dashboard", "Workspace overview"],
  ask: ["Ask GRC", "Source-grounded assistance"],
  documents: ["Documents", "Internal knowledge base"],
  assessments: ["Assessments", "Readiness tracking"],
  poams: ["POA&Ms", "Remediation management"],
  grc: ["GRC Fundamentals", "Learn the operating model"],
  cmmc: ["CMMC", "Defense industrial base readiness"],
  frameworks: ["Frameworks", "Compliance library"],
  architecture: ["Project", "Portfolio architecture"],
};

const statusLabels = {
  not_assessed: "Not assessed",
  implemented: "Implemented",
  partial: "Partially implemented",
  not_implemented: "Not implemented",
  not_applicable: "Not applicable",
};

const statusScores = {
  not_assessed: 0,
  implemented: 100,
  partial: 50,
  not_implemented: 0,
  not_applicable: 0,
};

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, index)).toFixed(index ? 1 : 0)} ${units[index]}`;
}

function formatDate(value) {
  if (!value) return "Not set";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", year: "numeric" }).format(date);
}

function relativeTime(value) {
  if (!value) return "";
  const date = new Date(value);
  const seconds = Math.round((date.getTime() - Date.now()) / 1000);
  const formatter = new Intl.RelativeTimeFormat(undefined, { numeric: "auto" });
  const ranges = [[60, "second"], [60, "minute"], [24, "hour"], [30, "day"], [12, "month"], [Infinity, "year"]];
  let amount = seconds;
  for (const [limit, unit] of ranges) {
    if (Math.abs(amount) < limit) return formatter.format(Math.round(amount), unit);
    amount /= limit;
  }
  return "";
}

async function api(path, options = {}) {
  const response = await fetch(path, options);
  let data = {};
  try { data = await response.json(); } catch (_) { data = {}; }
  if (!response.ok) throw new Error(data.detail || data.message || "Request failed.");
  return data;
}

function toast(message, error = false) {
  const element = document.getElementById("toast");
  element.textContent = message;
  element.classList.toggle("error", error);
  element.classList.add("show");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => element.classList.remove("show"), 3200);
}

function navigate(route) {
  if (!routeMeta[route]) route = "dashboard";
  state.route = route;
  document.querySelectorAll(".page").forEach(page => page.classList.toggle("active", page.id === `page-${route}`));
  document.querySelectorAll(".nav-item").forEach(item => item.classList.toggle("active", item.dataset.route === route));
  document.getElementById("pageTitle").textContent = routeMeta[route][0];
  document.getElementById("pageKicker").textContent = routeMeta[route][1];
  document.getElementById("sidebar").classList.remove("open");
  if (location.hash !== `#${route}`) history.replaceState(null, "", `#${route}`);
  window.scrollTo({ top: 0, behavior: "smooth" });

  if (route === "dashboard") loadDashboard();
  if (route === "documents") loadDocuments();
  if (route === "assessments") loadAssessments();
  if (route === "poams") loadPoams();
}

async function loadConfig() {
  try {
    state.config = await api("/api/config");
    document.getElementById("aiStatus").textContent = state.config.openai_configured ? "AI services configured" : "OpenAI key required";
    document.getElementById("uploadLimit").textContent = state.config.max_upload_mb;
    if (!state.config.openai_configured) {
      toast("Add OPENAI_API_KEY to .env before uploading or asking questions.", true);
    }
  } catch (error) {
    document.getElementById("aiStatus").textContent = "Backend unavailable";
  }
}

function assessmentScore(item) {
  return statusScores[item.status] ?? 0;
}

async function loadDashboard() {
  try {
    const data = await api("/api/dashboard");
    state.dashboard = data;
    document.getElementById("metricReadiness").textContent = `${data.readiness_score}%`;
    document.getElementById("metricProgress").textContent = `${data.assessment_progress}%`;
    document.getElementById("metricEvidence").textContent = `${data.evidence_coverage}%`;
    document.getElementById("metricPoams").textContent = data.open_poams;
    document.getElementById("metricHighRisk").textContent = `${data.high_risk_poams} high-risk items`;
    document.getElementById("snapshotDocuments").textContent = data.documents;
    document.getElementById("snapshotChunks").textContent = data.document_chunks;
    document.getElementById("snapshotRisk").textContent = data.high_risk_poams;
    document.getElementById("donutValue").textContent = `${data.readiness_score}%`;
    document.getElementById("readinessDonut").style.setProperty("--value", data.readiness_score);

    const families = data.assessments.slice(0, 8);
    document.getElementById("dashboardFamilies").innerHTML = families.map(item => {
      const score = assessmentScore(item);
      return `<div class="family-bar"><span title="${escapeHtml(item.family)}">${escapeHtml(item.family)}</span><div class="progress-track"><div class="progress-fill" style="width:${score}%"></div></div><strong>${score}%</strong></div>`;
    }).join("");

    const activities = data.activities || [];
    document.getElementById("activityList").innerHTML = activities.length ? activities.map(item => `
      <div class="activity-item"><i></i><div><strong>${escapeHtml(item.action)}</strong><small>${escapeHtml(item.detail)}</small></div><time>${escapeHtml(relativeTime(item.created_at))}</time></div>
    `).join("") : '<p class="empty-state">No activity yet. Upload a document or update an assessment to begin.</p>';
  } catch (error) {
    toast(error.message, true);
  }
}

function setMode(mode) {
  state.mode = mode;
  document.querySelectorAll(".mode-button").forEach(button => button.classList.toggle("active", button.dataset.mode === mode));
  const notice = document.getElementById("modeNotice");
  const textarea = document.getElementById("questionInput");
  const suggestions = document.getElementById("promptSuggestions");
  const content = {
    organization: {
      notice: '<strong>Organization mode:</strong> unsupported questions return “I don\'t know based on the provided documents.”',
      placeholder: "What does our incident response policy require after a suspected breach?",
      prompts: ["What is our password policy?", "How do I report an incident?", "Who approves privileged access?"],
      label: "Organization documents",
    },
    grc: {
      notice: '<strong>GRC Knowledge mode:</strong> answers use a curated, source-linked knowledge base and do not claim to be your organization’s policy.',
      placeholder: "What is the difference between a policy, standard, and procedure?",
      prompts: ["What makes evidence defensible?", "What is a POA&M?", "How does CMMC Level 2 work?"],
      label: "Curated GRC knowledge",
    },
    combined: {
      notice: '<strong>Combined mode:</strong> answers distinguish internal document requirements from general GRC guidance.',
      placeholder: "Compare our access review process with general GRC evidence practices.",
      prompts: ["Where does our policy differ from general guidance?", "What evidence supports our procedure?", "What gaps are visible in our documents?"],
      label: "Combined sources",
    },
  }[mode];
  notice.innerHTML = content.notice;
  textarea.placeholder = content.placeholder;
  suggestions.innerHTML = content.prompts.map(prompt => `<button>${escapeHtml(prompt)}</button>`).join("");
  document.getElementById("answerMode").textContent = content.label;
}

async function askQuestion() {
  const question = document.getElementById("questionInput").value.trim();
  if (!question) return toast("Enter a question first.", true);
  const button = document.getElementById("askButton");
  const answer = document.getElementById("answerContent");
  const citations = document.getElementById("citationList");
  button.disabled = true;
  button.textContent = "Retrieving…";
  answer.classList.remove("muted");
  answer.textContent = "Searching the selected sources and checking whether the answer is supported…";
  citations.innerHTML = "";

  try {
    const data = await api("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, mode: state.mode }),
    });
    answer.textContent = data.answer;
    citations.innerHTML = data.citations?.length ? data.citations.map(citation => `
      <article class="citation">
        <div class="citation-top"><div><span class="citation-number">[${citation.number}]</span> <strong>${escapeHtml(citation.source_name)}</strong></div><small>${escapeHtml(citation.source_type)} · relevance ${citation.score}</small></div>
        <small>${escapeHtml(citation.reference || "Source excerpt")}</small>
        <p>${escapeHtml(citation.preview)}${citation.preview.length >= 520 ? "…" : ""}</p>
        ${citation.source_url ? `<a href="${escapeHtml(citation.source_url)}" target="_blank" rel="noreferrer">Open official source ↗</a>` : ""}
      </article>
    `).join("") : "";
    loadDashboard();
  } catch (error) {
    answer.textContent = error.message;
    toast(error.message, true);
  } finally {
    button.disabled = false;
    button.textContent = "Generate answer";
  }
}

function renderSelectedFiles() {
  const container = document.getElementById("selectedFiles");
  const button = document.getElementById("uploadButton");
  if (!state.selectedFiles.length) {
    container.innerHTML = "";
    document.getElementById("uploadStatus").textContent = "No files selected.";
    button.disabled = true;
    return;
  }
  container.innerHTML = state.selectedFiles.map(file => `<div class="selected-file"><span>${escapeHtml(file.name)}</span><span>${formatBytes(file.size)}</span></div>`).join("");
  document.getElementById("uploadStatus").textContent = `${state.selectedFiles.length} file(s) ready.`;
  button.disabled = false;
}

async function uploadDocuments() {
  if (!state.selectedFiles.length) return;
  const button = document.getElementById("uploadButton");
  const status = document.getElementById("uploadStatus");
  const form = new FormData();
  state.selectedFiles.forEach(file => form.append("files", file));
  button.disabled = true;
  button.textContent = "Indexing…";
  status.textContent = "Extracting text, chunking content, and creating embeddings…";
  try {
    const data = await api("/api/documents/upload", { method: "POST", body: form });
    toast(data.message);
    state.selectedFiles = [];
    document.getElementById("fileInput").value = "";
    renderSelectedFiles();
    await loadDocuments();
    await loadDashboard();
  } catch (error) {
    status.textContent = error.message;
    toast(error.message, true);
  } finally {
    button.textContent = "Upload and index";
    button.disabled = state.selectedFiles.length === 0;
  }
}

async function loadDocuments() {
  try {
    const data = await api("/api/documents");
    document.getElementById("documentCount").textContent = data.total_documents;
    const list = document.getElementById("documentList");
    list.innerHTML = data.documents.length ? data.documents.map(item => `
      <div class="document-row">
        <div class="file-icon">${escapeHtml(item.extension.replace(".", "").toUpperCase())}</div>
        <div class="document-meta"><strong>${escapeHtml(item.name)}</strong><small>${formatBytes(item.size_bytes)} · indexed ${formatDate(item.created_at)}</small></div>
        <div class="document-chunks">${item.chunk_count} chunks</div>
        <button class="delete-icon" data-delete-document="${item.id}" title="Delete document">×</button>
      </div>
    `).join("") : '<p class="empty-state">No organization documents are indexed yet.</p>';
  } catch (error) {
    toast(error.message, true);
  }
}

async function deleteDocument(id) {
  if (!confirm("Delete this document and all indexed chunks?")) return;
  try {
    const data = await api(`/api/documents/${id}`, { method: "DELETE" });
    toast(data.message);
    await loadDocuments();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

async function clearDocuments() {
  if (!confirm("Delete every uploaded organization document and all indexed chunks?")) return;
  try {
    const data = await api("/api/documents", { method: "DELETE" });
    toast(data.message);
    await loadDocuments();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

async function loadAssessments() {
  try {
    const data = await api("/api/assessments");
    const items = data.assessments;
    const applicable = items.filter(item => item.status !== "not_applicable");
    const score = applicable.length ? Math.round(applicable.reduce((sum, item) => sum + assessmentScore(item), 0) / applicable.length) : 0;
    document.getElementById("assessmentScore").textContent = `${score}%`;
    document.getElementById("assessmentList").innerHTML = items.map(item => `
      <article class="assessment-item" data-assessment="${item.id}">
        <div class="assessment-summary">
          <div class="family-code">${escapeHtml(item.code)}</div>
          <div class="family-title"><strong>${escapeHtml(item.family)}</strong><small>${escapeHtml(item.framework)}</small></div>
          <select class="status-select" data-assessment-status="${item.id}">
            ${Object.entries(statusLabels).map(([value, label]) => `<option value="${value}" ${item.status === value ? "selected" : ""}>${label}</option>`).join("")}
          </select>
          <div class="evidence-chip">${item.evidence_count} evidence item${item.evidence_count === 1 ? "" : "s"}</div>
          <button class="expand-assessment" data-expand-assessment="${item.id}" aria-label="Expand ${escapeHtml(item.family)}">⌄</button>
        </div>
        <div class="assessment-detail">
          <label>Owner<input value="${escapeHtml(item.owner)}" data-owner="${item.id}" placeholder="Assign owner" /></label>
          <label>Evidence count<input type="number" min="0" value="${item.evidence_count}" data-evidence="${item.id}" /></label>
          <label>Notes<textarea data-notes="${item.id}" placeholder="Implementation, evidence, or gap notes">${escapeHtml(item.notes)}</textarea></label>
          <button class="button" data-save-assessment="${item.id}">Save</button>
        </div>
      </article>
    `).join("");
  } catch (error) { toast(error.message, true); }
}

async function patchAssessment(id, fields, quiet = false) {
  try {
    await api(`/api/assessments/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(fields),
    });
    if (!quiet) toast("Assessment updated.");
    await loadAssessments();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

async function loadPoams() {
  try {
    const data = await api("/api/poams");
    const groups = [
      { title: "Open", statuses: ["open", "blocked"] },
      { title: "In progress", statuses: ["in_progress"] },
      { title: "Resolved", statuses: ["closed", "accepted"] },
    ];
    document.getElementById("poamBoard").innerHTML = groups.map(group => {
      const items = data.poams.filter(item => group.statuses.includes(item.status));
      return `<section class="poam-column"><div class="poam-column-header"><strong>${group.title}</strong><span>${items.length}</span></div>${items.length ? items.map(renderPoamCard).join("") : '<p class="empty-state">No items</p>'}</section>`;
    }).join("");
  } catch (error) { toast(error.message, true); }
}

function renderPoamCard(item) {
  return `<article class="poam-card">
    <div class="poam-card-top"><strong>${escapeHtml(item.title)}</strong><span class="severity ${escapeHtml(item.severity)}">${escapeHtml(item.severity)}</span></div>
    <p>${escapeHtml(item.description || "No description provided.")}</p>
    <div class="poam-meta"><span>Control: ${escapeHtml(item.control_ref || "Not linked")}</span><span>Owner: ${escapeHtml(item.owner || "Unassigned")}</span><span>Target: ${escapeHtml(item.due_date || "Not set")}</span></div>
    <div class="poam-actions"><select data-poam-status="${item.id}">${["open","in_progress","blocked","closed","accepted"].map(value => `<option value="${value}" ${item.status === value ? "selected" : ""}>${value.replaceAll("_", " ")}</option>`).join("")}</select><button data-delete-poam="${item.id}" title="Delete">Delete</button></div>
  </article>`;
}

async function createPoam(form) {
  const payload = Object.fromEntries(new FormData(form).entries());
  try {
    await api("/api/poams", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    form.reset();
    document.getElementById("poamFormCard").classList.add("hidden");
    toast("POA&M item created.");
    await loadPoams();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

async function updatePoamStatus(id, status) {
  try {
    await api(`/api/poams/${id}`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }),
    });
    toast("POA&M status updated.");
    await loadPoams();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

async function removePoam(id) {
  if (!confirm("Delete this POA&M item?")) return;
  try {
    await api(`/api/poams/${id}`, { method: "DELETE" });
    toast("POA&M item deleted.");
    await loadPoams();
    await loadDashboard();
  } catch (error) { toast(error.message, true); }
}

function bindEvents() {
  document.addEventListener("click", event => {
    const nav = event.target.closest("[data-route]");
    const go = event.target.closest("[data-go]");
    const mode = event.target.closest("[data-mode]");
    const prompt = event.target.closest("#promptSuggestions button");
    const deleteDoc = event.target.closest("[data-delete-document]");
    const expand = event.target.closest("[data-expand-assessment]");
    const saveAssessment = event.target.closest("[data-save-assessment]");
    const deletePoamButton = event.target.closest("[data-delete-poam]");

    if (nav) navigate(nav.dataset.route);
    if (go) navigate(go.dataset.go);
    if (mode) setMode(mode.dataset.mode);
    if (prompt) document.getElementById("questionInput").value = prompt.textContent;
    if (deleteDoc) deleteDocument(deleteDoc.dataset.deleteDocument);
    if (expand) document.querySelector(`[data-assessment="${expand.dataset.expandAssessment}"]`).classList.toggle("open");
    if (saveAssessment) {
      const id = saveAssessment.dataset.saveAssessment;
      patchAssessment(id, {
        owner: document.querySelector(`[data-owner="${id}"]`).value,
        evidence_count: Number(document.querySelector(`[data-evidence="${id}"]`).value || 0),
        notes: document.querySelector(`[data-notes="${id}"]`).value,
      });
    }
    if (deletePoamButton) removePoam(deletePoamButton.dataset.deletePoam);
  });

  document.addEventListener("change", event => {
    if (event.target.matches("[data-assessment-status]")) patchAssessment(event.target.dataset.assessmentStatus, { status: event.target.value }, true);
    if (event.target.matches("[data-poam-status]")) updatePoamStatus(event.target.dataset.poamStatus, event.target.value);
  });

  document.getElementById("menuButton").addEventListener("click", () => document.getElementById("sidebar").classList.toggle("open"));
  document.getElementById("askButton").addEventListener("click", askQuestion);
  document.getElementById("questionInput").addEventListener("keydown", event => {
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") askQuestion();
  });
  document.getElementById("copyAnswer").addEventListener("click", async () => {
    await navigator.clipboard.writeText(document.getElementById("answerContent").textContent);
    toast("Answer copied.");
  });

  const fileInput = document.getElementById("fileInput");
  const uploadZone = document.getElementById("uploadZone");
  document.getElementById("browseButton").addEventListener("click", event => { event.preventDefault(); fileInput.click(); });
  fileInput.addEventListener("change", () => { state.selectedFiles = Array.from(fileInput.files); renderSelectedFiles(); });
  ["dragenter", "dragover"].forEach(name => uploadZone.addEventListener(name, event => { event.preventDefault(); uploadZone.classList.add("dragging"); }));
  ["dragleave", "drop"].forEach(name => uploadZone.addEventListener(name, event => { event.preventDefault(); uploadZone.classList.remove("dragging"); }));
  uploadZone.addEventListener("drop", event => { state.selectedFiles = Array.from(event.dataTransfer.files); renderSelectedFiles(); });
  document.getElementById("uploadButton").addEventListener("click", uploadDocuments);
  document.getElementById("clearDocuments").addEventListener("click", clearDocuments);

  document.getElementById("newPoamButton").addEventListener("click", () => document.getElementById("poamFormCard").classList.remove("hidden"));
  document.getElementById("closePoamForm").addEventListener("click", () => document.getElementById("poamFormCard").classList.add("hidden"));
  document.getElementById("poamForm").addEventListener("submit", event => { event.preventDefault(); createPoam(event.target); });
  window.addEventListener("hashchange", () => navigate(location.hash.slice(1) || "dashboard"));
}

async function init() {
  bindEvents();
  setMode("organization");
  await loadConfig();
  navigate(location.hash.slice(1) || "dashboard");
}

init();
