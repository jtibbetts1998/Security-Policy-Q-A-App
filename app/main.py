from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import (
    ALLOWED_EXTENSIONS,
    APP_NAME,
    MAX_UPLOAD_MB,
    OPENAI_API_KEY,
    STATIC_DIR,
    UPLOAD_DIR,
)
from app.database import (
    add_document_chunks,
    clear_documents,
    create_document,
    create_poam,
    dashboard_summary,
    delete_document,
    delete_poam,
    init_db,
    list_assessments,
    list_documents,
    list_poams,
    log_activity,
    update_assessment,
    update_poam,
)
from app.extract import extract_text
from app.rag import answer_question, chunk_text, embed_texts
from app.schemas import AskRequest, AssessmentUpdate, PoamCreate, PoamUpdate

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title=APP_NAME, version="2.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": APP_NAME}


@app.get("/api/config")
def config() -> dict[str, object]:
    return {
        "app_name": APP_NAME,
        "openai_configured": bool(OPENAI_API_KEY),
        "max_upload_mb": MAX_UPLOAD_MB,
        "supported_extensions": sorted(ALLOWED_EXTENSIONS),
    }


@app.get("/api/dashboard")
def dashboard() -> dict[str, object]:
    return dashboard_summary()


@app.get("/api/documents")
def documents() -> dict[str, object]:
    items = list_documents()
    return {
        "documents": items,
        "total_documents": len(items),
        "total_chunks": sum(item["chunk_count"] for item in items),
    }


@app.post("/api/documents/upload")
async def upload_documents(files: list[UploadFile] = File(...)) -> dict[str, object]:
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="OpenAI is not configured. Add OPENAI_API_KEY to the .env file.",
        )
    if not files:
        raise HTTPException(status_code=400, detail="Choose at least one document.")

    results = []
    for file in files:
        original_name = Path(file.filename or "document").name
        extension = Path(original_name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type for {original_name}. Supported types: PDF, DOCX, TXT, and MD.",
            )

        content = await file.read()
        if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail=f"{original_name} exceeds the {MAX_UPLOAD_MB} MB upload limit.",
            )

        stored_name = f"{uuid4().hex}{extension}"
        path = UPLOAD_DIR / stored_name
        path.write_bytes(content)
        document_id: int | None = None

        try:
            extracted = extract_text(path)
            text_chunks = chunk_text(extracted, original_name)
            if not text_chunks:
                raise ValueError("No readable text was found. Scanned PDFs require OCR, which is not included yet.")

            embeddings = embed_texts([item["content"] for item in text_chunks])
            indexed_chunks = [
                {**item, "embedding": embedding}
                for item, embedding in zip(text_chunks, embeddings)
            ]
            document_id = create_document(
                original_name, stored_name, extension, len(content)
            )
            add_document_chunks(document_id, original_name, indexed_chunks)
            results.append(
                {
                    "id": document_id,
                    "name": original_name,
                    "chunks": len(indexed_chunks),
                }
            )
            log_activity("Document indexed", f"{original_name} · {len(indexed_chunks)} chunks")
        except Exception as exc:
            path.unlink(missing_ok=True)
            if document_id is not None:
                delete_document(document_id)
            raise HTTPException(
                status_code=400,
                detail=f"Could not process {original_name}: {exc}",
            ) from exc

    return {"message": "Documents uploaded and indexed.", "uploaded": results}


@app.delete("/api/documents/{document_id}")
def remove_document(document_id: int) -> dict[str, str]:
    item = delete_document(document_id)
    if not item:
        raise HTTPException(status_code=404, detail="Document not found.")
    (UPLOAD_DIR / item["stored_name"]).unlink(missing_ok=True)
    log_activity("Document deleted", item["name"])
    return {"message": f"Deleted {item['name']}."}


@app.delete("/api/documents")
def remove_all_documents() -> dict[str, str]:
    stored_names = clear_documents()
    for stored_name in stored_names:
        (UPLOAD_DIR / stored_name).unlink(missing_ok=True)
    log_activity("Documents cleared", f"Removed {len(stored_names)} documents")
    return {"message": "All organization documents were deleted."}


@app.post("/api/ask")
def ask(payload: AskRequest) -> dict[str, object]:
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="OpenAI is not configured. Add OPENAI_API_KEY to the .env file.",
        )
    result = answer_question(payload.question.strip(), payload.mode)
    log_activity("Question asked", f"{payload.mode}: {payload.question[:90]}")
    return result


@app.get("/api/assessments")
def assessments() -> dict[str, object]:
    return {
        "framework": "CMMC Level 2 / NIST SP 800-171 Revision 2",
        "disclaimer": "This is a readiness indicator, not an official CMMC or SPRS score.",
        "assessments": list_assessments(),
    }


@app.patch("/api/assessments/{assessment_id}")
def patch_assessment(
    assessment_id: int, payload: AssessmentUpdate
) -> dict[str, object]:
    fields = payload.model_dump(exclude_none=True)
    item = update_assessment(assessment_id, fields)
    if not item:
        raise HTTPException(status_code=404, detail="Assessment item not found.")
    log_activity("Assessment updated", f"{item['code']} · {item['status']}")
    return item


@app.get("/api/poams")
def poams() -> dict[str, object]:
    return {
        "disclaimer": "POA&M eligibility and closeout rules depend on the applicable framework and contract.",
        "poams": list_poams(),
    }


@app.post("/api/poams")
def add_poam(payload: PoamCreate) -> dict[str, object]:
    item = create_poam(payload.model_dump())
    log_activity("POA&M created", item["title"])
    return item


@app.patch("/api/poams/{poam_id}")
def patch_poam(poam_id: int, payload: PoamUpdate) -> dict[str, object]:
    item = update_poam(poam_id, payload.model_dump(exclude_none=True))
    if not item:
        raise HTTPException(status_code=404, detail="POA&M item not found.")
    log_activity("POA&M updated", f"{item['title']} · {item['status']}")
    return item


@app.delete("/api/poams/{poam_id}")
def remove_poam(poam_id: int) -> dict[str, str]:
    if not delete_poam(poam_id):
        raise HTTPException(status_code=404, detail="POA&M item not found.")
    log_activity("POA&M deleted", f"Item {poam_id}")
    return {"message": "POA&M item deleted."}
