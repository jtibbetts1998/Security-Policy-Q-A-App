from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_MB, OPENAI_API_KEY
from app.extract import extract_text
from app.rag import answer_question, chunk_text, embed_texts, retrieve
from app.store import UPLOAD_DIR, clear_all, document_summary, ensure_storage, load_index, save_index

ensure_storage()

app = FastAPI(title="Security Policy Q&A App")

app.mount("/static", StaticFiles(directory="static"), name="static")


class AskRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/documents")
def documents():
    return document_summary()


@app.delete("/api/documents")
def delete_documents():
    clear_all()
    return {"message": "All uploaded documents and indexed chunks were deleted."}


@app.post("/api/upload")
async def upload_documents(files: list[UploadFile] = File(...)):
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured. Add it to your .env file.")

    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one file.")

    index = load_index()
    total_added = 0
    uploaded = []

    for file in files:
        original_name = file.filename or "document"
        suffix = Path(original_name).suffix.lower()

        if suffix not in ALLOWED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {suffix}")

        content = await file.read()

        if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"{original_name} exceeds {MAX_UPLOAD_MB} MB limit.")

        stored_name = f"{uuid4().hex}{suffix}"
        path = UPLOAD_DIR / stored_name
        path.write_bytes(content)

        try:
            text = extract_text(path)
        except Exception as exc:
            path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"Could not extract text from {original_name}: {exc}")

        chunks = chunk_text(text, source=original_name)

        if not chunks:
            path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail=f"No readable text found in {original_name}.")

        embeddings = embed_texts([chunk["text"] for chunk in chunks])

        for chunk, embedding in zip(chunks, embeddings):
            index.append({
                "source": chunk["source"],
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
                "embedding": embedding,
            })

        total_added += len(chunks)
        uploaded.append({"name": original_name, "chunks": len(chunks)})

    save_index(index)

    return {
        "message": "Documents uploaded and indexed.",
        "uploaded": uploaded,
        "chunks_added": total_added,
        "total_chunks": len(index),
    }


@app.post("/api/ask")
def ask_question(payload: AskRequest):
    if not OPENAI_API_KEY:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured. Add it to your .env file.")

    question = payload.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question is required.")

    index = load_index()

    if not index:
        return {
            "answer": "I don't know based on the provided documents.",
            "citations": [],
        }

    chunks = retrieve(question, index)
    return answer_question(question, chunks)
