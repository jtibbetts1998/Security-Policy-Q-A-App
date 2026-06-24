import json
from pathlib import Path
from typing import Any

DATA_DIR = Path("data")
UPLOAD_DIR = DATA_DIR / "uploads"
INDEX_PATH = DATA_DIR / "index.json"


def ensure_storage() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not INDEX_PATH.exists():
        INDEX_PATH.write_text("[]", encoding="utf-8")


def load_index() -> list[dict[str, Any]]:
    ensure_storage()
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_index(index: list[dict[str, Any]]) -> None:
    ensure_storage()
    INDEX_PATH.write_text(json.dumps(index, indent=2), encoding="utf-8")


def clear_all() -> None:
    save_index([])
    for file_path in UPLOAD_DIR.glob("*"):
        if file_path.is_file():
            file_path.unlink()


def document_summary() -> dict[str, Any]:
    index = load_index()
    documents: dict[str, int] = {}

    for item in index:
        source = item.get("source", "Unknown")
        documents[source] = documents.get(source, 0) + 1

    return {
        "documents": [{"name": name, "chunks": chunks} for name, chunks in sorted(documents.items())],
        "total_chunks": len(index),
    }
