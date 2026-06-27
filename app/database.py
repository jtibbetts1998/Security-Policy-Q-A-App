from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DATABASE_PATH, DATA_DIR, UPLOAD_DIR
from app.knowledge import KNOWLEDGE_ENTRIES


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


ASSESSMENT_FAMILIES = [
    ("AC", "Access Control"),
    ("AT", "Awareness and Training"),
    ("AU", "Audit and Accountability"),
    ("CM", "Configuration Management"),
    ("IA", "Identification and Authentication"),
    ("IR", "Incident Response"),
    ("MA", "Maintenance"),
    ("MP", "Media Protection"),
    ("PS", "Personnel Security"),
    ("PE", "Physical Protection"),
    ("RA", "Risk Assessment"),
    ("CA", "Security Assessment"),
    ("SC", "System and Communications Protection"),
    ("SI", "System and Information Integrity"),
]


def init_db() -> None:
    with get_connection() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stored_name TEXT NOT NULL UNIQUE,
                extension TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER,
                source_type TEXT NOT NULL CHECK(source_type IN ('organization', 'grc')),
                source_name TEXT NOT NULL,
                source_url TEXT,
                reference TEXT,
                content TEXT NOT NULL,
                embedding TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                framework TEXT NOT NULL,
                code TEXT NOT NULL,
                family TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'not_assessed',
                owner TEXT NOT NULL DEFAULT '',
                evidence_count INTEGER NOT NULL DEFAULT 0,
                notes TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                UNIQUE(framework, code)
            );

            CREATE TABLE IF NOT EXISTS poams (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                control_ref TEXT NOT NULL DEFAULT '',
                severity TEXT NOT NULL DEFAULT 'medium',
                owner TEXT NOT NULL DEFAULT '',
                due_date TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'open',
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        assessment_count = db.execute("SELECT COUNT(*) FROM assessments").fetchone()[0]
        if assessment_count == 0:
            timestamp = utc_now()
            db.executemany(
                """
                INSERT INTO assessments (framework, code, family, status, owner, evidence_count, notes, updated_at)
                VALUES ('CMMC L2 / NIST 800-171 R2', ?, ?, 'not_assessed', '', 0, '', ?)
                """,
                [(code, family, timestamp) for code, family in ASSESSMENT_FAMILIES],
            )

        grc_count = db.execute("SELECT COUNT(*) FROM chunks WHERE source_type = 'grc'").fetchone()[0]
        if grc_count == 0:
            timestamp = utc_now()
            db.executemany(
                """
                INSERT INTO chunks (
                    document_id, source_type, source_name, source_url, reference, content, embedding, created_at
                ) VALUES (NULL, 'grc', ?, ?, ?, ?, NULL, ?)
                """,
                [
                    (
                        entry["source_name"],
                        entry["source_url"],
                        entry["reference"],
                        f"{entry['title']}. {entry['content']}",
                        timestamp,
                    )
                    for entry in KNOWLEDGE_ENTRIES
                ],
            )


def log_activity(action: str, detail: str) -> None:
    with get_connection() as db:
        db.execute(
            "INSERT INTO activity (action, detail, created_at) VALUES (?, ?, ?)",
            (action, detail, utc_now()),
        )


def create_document(name: str, stored_name: str, extension: str, size_bytes: int) -> int:
    with get_connection() as db:
        cursor = db.execute(
            """
            INSERT INTO documents (name, stored_name, extension, size_bytes, chunk_count, created_at)
            VALUES (?, ?, ?, ?, 0, ?)
            """,
            (name, stored_name, extension, size_bytes, utc_now()),
        )
        return int(cursor.lastrowid)


def add_document_chunks(document_id: int, source_name: str, chunks: list[dict[str, Any]]) -> None:
    timestamp = utc_now()
    with get_connection() as db:
        db.executemany(
            """
            INSERT INTO chunks (
                document_id, source_type, source_name, source_url, reference, content, embedding, created_at
            ) VALUES (?, 'organization', ?, NULL, ?, ?, ?, ?)
            """,
            [
                (
                    document_id,
                    source_name,
                    chunk["reference"],
                    chunk["content"],
                    json.dumps(chunk["embedding"]),
                    timestamp,
                )
                for chunk in chunks
            ],
        )
        db.execute(
            "UPDATE documents SET chunk_count = ? WHERE id = ?",
            (len(chunks), document_id),
        )


def list_documents() -> list[dict[str, Any]]:
    with get_connection() as db:
        rows = db.execute(
            """
            SELECT id, name, extension, size_bytes, chunk_count, created_at
            FROM documents ORDER BY created_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


def delete_document(document_id: int) -> dict[str, Any] | None:
    with get_connection() as db:
        row = db.execute(
            "SELECT id, name, stored_name FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if not row:
            return None
        db.execute("DELETE FROM documents WHERE id = ?", (document_id,))
    return dict(row)


def clear_documents() -> list[str]:
    with get_connection() as db:
        rows = db.execute("SELECT stored_name FROM documents").fetchall()
        db.execute("DELETE FROM documents")
    return [row["stored_name"] for row in rows]


def get_retrieval_chunks(mode: str) -> list[dict[str, Any]]:
    if mode == "organization":
        where = "source_type = 'organization'"
    elif mode == "grc":
        where = "source_type = 'grc'"
    else:
        where = "source_type IN ('organization', 'grc')"

    with get_connection() as db:
        rows = db.execute(
            f"""
            SELECT id, source_type, source_name, source_url, reference, content, embedding
            FROM chunks WHERE {where} AND embedding IS NOT NULL
            """
        ).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        item["embedding"] = json.loads(item["embedding"])
        results.append(item)
    return results


def get_unembedded_grc_chunks() -> list[dict[str, Any]]:
    with get_connection() as db:
        rows = db.execute(
            """
            SELECT id, content FROM chunks
            WHERE source_type = 'grc' AND embedding IS NULL
            ORDER BY id
            """
        ).fetchall()
    return [dict(row) for row in rows]


def save_chunk_embeddings(items: list[tuple[int, list[float]]]) -> None:
    with get_connection() as db:
        db.executemany(
            "UPDATE chunks SET embedding = ? WHERE id = ?",
            [(json.dumps(embedding), chunk_id) for chunk_id, embedding in items],
        )


def list_assessments() -> list[dict[str, Any]]:
    with get_connection() as db:
        rows = db.execute(
            """
            SELECT id, framework, code, family, status, owner, evidence_count, notes, updated_at
            FROM assessments ORDER BY id
            """
        ).fetchall()
    return [dict(row) for row in rows]


def update_assessment(assessment_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
    allowed = {"status", "owner", "evidence_count", "notes"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return get_assessment(assessment_id)

    updates["updated_at"] = utc_now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    values = list(updates.values()) + [assessment_id]

    with get_connection() as db:
        db.execute(f"UPDATE assessments SET {assignments} WHERE id = ?", values)
    return get_assessment(assessment_id)


def get_assessment(assessment_id: int) -> dict[str, Any] | None:
    with get_connection() as db:
        row = db.execute(
            "SELECT * FROM assessments WHERE id = ?", (assessment_id,)
        ).fetchone()
    return dict(row) if row else None


def list_poams() -> list[dict[str, Any]]:
    with get_connection() as db:
        rows = db.execute("SELECT * FROM poams ORDER BY created_at DESC").fetchall()
    return [dict(row) for row in rows]


def create_poam(payload: dict[str, Any]) -> dict[str, Any]:
    timestamp = utc_now()
    with get_connection() as db:
        cursor = db.execute(
            """
            INSERT INTO poams (
                title, control_ref, severity, owner, due_date, status, description, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["title"],
                payload.get("control_ref", ""),
                payload.get("severity", "medium"),
                payload.get("owner", ""),
                payload.get("due_date", ""),
                payload.get("status", "open"),
                payload.get("description", ""),
                timestamp,
                timestamp,
            ),
        )
        poam_id = int(cursor.lastrowid)
    return get_poam(poam_id)  # type: ignore[return-value]


def get_poam(poam_id: int) -> dict[str, Any] | None:
    with get_connection() as db:
        row = db.execute("SELECT * FROM poams WHERE id = ?", (poam_id,)).fetchone()
    return dict(row) if row else None


def update_poam(poam_id: int, fields: dict[str, Any]) -> dict[str, Any] | None:
    allowed = {"title", "control_ref", "severity", "owner", "due_date", "status", "description"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return get_poam(poam_id)

    updates["updated_at"] = utc_now()
    assignments = ", ".join(f"{key} = ?" for key in updates)
    values = list(updates.values()) + [poam_id]

    with get_connection() as db:
        db.execute(f"UPDATE poams SET {assignments} WHERE id = ?", values)
    return get_poam(poam_id)


def delete_poam(poam_id: int) -> bool:
    with get_connection() as db:
        cursor = db.execute("DELETE FROM poams WHERE id = ?", (poam_id,))
    return cursor.rowcount > 0


def dashboard_summary() -> dict[str, Any]:
    assessments = list_assessments()
    status_weights = {
        "implemented": 1.0,
        "partial": 0.5,
        "not_implemented": 0.0,
        "not_assessed": 0.0,
    }
    applicable = [item for item in assessments if item["status"] != "not_applicable"]
    score = 0
    if applicable:
        score = round(
            100 * sum(status_weights.get(item["status"], 0.0) for item in applicable) / len(applicable)
        )

    assessed = sum(1 for item in applicable if item["status"] != "not_assessed")
    evidence_coverage = 0
    if applicable:
        evidence_coverage = round(
            100 * sum(1 for item in applicable if item["evidence_count"] > 0) / len(applicable)
        )

    documents = list_documents()
    poams = list_poams()

    with get_connection() as db:
        activities = [
            dict(row)
            for row in db.execute(
                "SELECT action, detail, created_at FROM activity ORDER BY id DESC LIMIT 8"
            ).fetchall()
        ]

    return {
        "readiness_score": score,
        "assessment_progress": round(100 * assessed / len(applicable)) if applicable else 0,
        "evidence_coverage": evidence_coverage,
        "documents": len(documents),
        "document_chunks": sum(item["chunk_count"] for item in documents),
        "open_poams": sum(1 for item in poams if item["status"] not in {"closed", "accepted"}),
        "high_risk_poams": sum(
            1 for item in poams if item["severity"] in {"high", "critical"} and item["status"] not in {"closed", "accepted"}
        ),
        "assessments": assessments,
        "activities": activities,
    }
