const filesInput = document.getElementById("files");
const selectedFiles = document.getElementById("selectedFiles");
const uploadBtn = document.getElementById("uploadBtn");
const clearBtn = document.getElementById("clearBtn");
const askBtn = document.getElementById("askBtn");
const questionInput = document.getElementById("question");
const uploadStatus = document.getElementById("uploadStatus");
const documentList = document.getElementById("documentList");
const answerBox = document.getElementById("answer");
const citationsBox = document.getElementById("citations");

filesInput.addEventListener("change", () => {
  if (!filesInput.files.length) {
    selectedFiles.textContent = "";
    return;
  }

  selectedFiles.innerHTML = Array.from(filesInput.files)
    .map(file => `<div>${escapeHtml(file.name)}</div>`)
    .join("");
});

uploadBtn.addEventListener("click", async () => {
  if (!filesInput.files.length) {
    uploadStatus.textContent = "Choose at least one file first.";
    return;
  }

  const formData = new FormData();

  for (const file of filesInput.files) {
    formData.append("files", file);
  }

  setLoading(uploadBtn, true, "Indexing...");
  uploadStatus.textContent = "Uploading, extracting text, chunking, and creating embeddings...";

  try {
    const response = await fetch("/api/upload", {
      method: "POST",
      body: formData,
    });

    const data = await response.json();

    if (!response.ok) {
      uploadStatus.textContent = data.detail || "Upload failed.";
      return;
    }

    uploadStatus.textContent = `Indexed ${data.chunks_added} chunks from ${data.uploaded.length} document(s).`;
    filesInput.value = "";
    selectedFiles.textContent = "";
    await loadDocuments();
  } catch (error) {
    uploadStatus.textContent = "Upload failed. Check that the server is running and your API key is configured.";
  } finally {
    setLoading(uploadBtn, false, "Upload and index");
  }
});

clearBtn.addEventListener("click", async () => {
  const confirmed = confirm("Delete all uploaded documents and indexed chunks?");
  if (!confirmed) return;

  await fetch("/api/documents", { method: "DELETE" });

  answerBox.textContent = "No answer yet.";
  answerBox.classList.add("muted");
  citationsBox.textContent = "No citations yet.";
  citationsBox.classList.add("muted");
  uploadStatus.textContent = "All documents cleared.";

  await loadDocuments();
});

askBtn.addEventListener("click", async () => {
  const question = questionInput.value.trim();

  if (!question) {
    answerBox.textContent = "Enter a question first.";
    return;
  }

  setLoading(askBtn, true, "Asking...");
  answerBox.textContent = "Retrieving relevant document chunks and generating a grounded answer...";
  answerBox.classList.remove("muted");
  citationsBox.textContent = "";

  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ question }),
    });

    const data = await response.json();

    if (!response.ok) {
      answerBox.textContent = data.detail || "Question failed.";
      return;
    }

    answerBox.textContent = data.answer;

    if (!data.citations || data.citations.length === 0) {
      citationsBox.textContent = "No citations available.";
      citationsBox.classList.add("muted");
      return;
    }

    citationsBox.classList.remove("muted");
    citationsBox.innerHTML = data.citations.map(citation => `
      <article class="citation">
        <div class="citationHeader">
          <strong>${escapeHtml(citation.source)} — Chunk ${citation.chunk_id}</strong>
          <span>score ${citation.score}</span>
        </div>
        <p>${escapeHtml(citation.preview)}...</p>
      </article>
    `).join("");
  } catch (error) {
    answerBox.textContent = "Question failed. Check the server logs.";
  } finally {
    setLoading(askBtn, false, "Ask");
  }
});

async function loadDocuments() {
  const response = await fetch("/api/documents");
  const data = await response.json();

  if (!data.documents || data.documents.length === 0) {
    documentList.textContent = "No documents indexed yet.";
    documentList.classList.add("muted");
    return;
  }

  documentList.classList.remove("muted");
  documentList.innerHTML = data.documents.map(doc => `
    <div class="docRow">
      <span>${escapeHtml(doc.name)}</span>
      <small>${doc.chunks} chunks</small>
    </div>
  `).join("") + `<div class="total">${data.total_chunks} total chunks</div>`;
}

function setLoading(button, isLoading, label) {
  button.disabled = isLoading;
  button.textContent = label;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

loadDocuments();
