from __future__ import annotations

import math
import re
from typing import Any

from openai import OpenAI

from app.config import (
    OPENAI_API_KEY,
    OPENAI_CHAT_MODEL,
    OPENAI_EMBEDDING_MODEL,
    UNKNOWN_DOCUMENT_ANSWER,
    UNKNOWN_GRC_ANSWER,
)
from app.database import (
    get_retrieval_chunks,
    get_unembedded_grc_chunks,
    save_chunk_embeddings,
)


def get_client() -> OpenAI:
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not configured.")
    return OpenAI(api_key=OPENAI_API_KEY)


def chunk_text(text: str, source_name: str, chunk_size: int = 1200, overlap: int = 180) -> list[dict[str, str]]:
    normalized = re.sub(r"\r\n?", "\n", text)
    normalized = re.sub(r"[ \t]+", " ", normalized)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized).strip()
    if not normalized:
        return []

    chunks: list[dict[str, str]] = []
    start = 0
    chunk_number = 1

    while start < len(normalized):
        target_end = min(start + chunk_size, len(normalized))
        end = target_end

        if target_end < len(normalized):
            paragraph_break = normalized.rfind("\n\n", start + chunk_size // 2, target_end)
            sentence_break = normalized.rfind(". ", start + chunk_size // 2, target_end)
            best_break = max(paragraph_break, sentence_break)
            if best_break > start:
                end = best_break + (2 if best_break == sentence_break else 0)

        content = normalized[start:end].strip()
        if content:
            chunks.append(
                {
                    "reference": f"{source_name} · Chunk {chunk_number}",
                    "content": content,
                }
            )

        if end >= len(normalized):
            break
        start = max(end - overlap, start + 1)
        chunk_number += 1

    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    client = get_client()
    embeddings: list[list[float]] = []
    batch_size = 96
    for index in range(0, len(texts), batch_size):
        response = client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL,
            input=texts[index : index + batch_size],
        )
        embeddings.extend(item.embedding for item in response.data)
    return embeddings


def ensure_grc_embeddings() -> None:
    missing = get_unembedded_grc_chunks()
    if not missing:
        return
    embeddings = embed_texts([item["content"] for item in missing])
    save_chunk_embeddings(
        [(item["id"], embedding) for item, embedding in zip(missing, embeddings)]
    )


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve(question: str, mode: str, top_k: int = 7) -> list[dict[str, Any]]:
    if mode in {"grc", "combined"}:
        ensure_grc_embeddings()

    rows = get_retrieval_chunks(mode)
    if not rows:
        return []

    question_embedding = embed_texts([question])[0]
    scored = []
    for row in rows:
        score = cosine_similarity(question_embedding, row["embedding"])
        scored.append({**row, "score": score})

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]


def unknown_answer(mode: str) -> str:
    if mode == "organization":
        return UNKNOWN_DOCUMENT_ANSWER
    if mode == "grc":
        return UNKNOWN_GRC_ANSWER
    return "I don't know based on the uploaded documents or curated GRC knowledge base."


def answer_question(question: str, mode: str) -> dict[str, Any]:
    retrieved = retrieve(question, mode)
    if not retrieved:
        return {"answer": unknown_answer(mode), "citations": [], "mode": mode}

    threshold = 0.16 if mode != "organization" else 0.20
    if retrieved[0]["score"] < threshold:
        return {"answer": unknown_answer(mode), "citations": [], "mode": mode}

    context_blocks = []
    for number, item in enumerate(retrieved, start=1):
        source_label = "Organization document" if item["source_type"] == "organization" else "Curated GRC source"
        context_blocks.append(
            f"[{number}] {source_label}\n"
            f"Source: {item['source_name']}\n"
            f"Reference: {item.get('reference') or 'Not provided'}\n"
            f"URL: {item.get('source_url') or 'Not applicable'}\n"
            f"Excerpt: {item['content']}"
        )

    mode_rules = {
        "organization": (
            "Use only organization document excerpts. Never use general knowledge. "
            f"If the documents do not clearly support the answer, reply exactly: {UNKNOWN_DOCUMENT_ANSWER}"
        ),
        "grc": (
            "Use only the curated GRC excerpts. Do not claim organization-specific requirements. "
            f"If the excerpts do not clearly support the answer, reply exactly: {UNKNOWN_GRC_ANSWER}"
        ),
        "combined": (
            "Use only the supplied excerpts. Clearly distinguish internal document requirements from general GRC guidance. "
            "Do not present general guidance as an organization policy. If neither source set supports the answer, reply exactly: "
            "I don't know based on the uploaded documents or curated GRC knowledge base."
        ),
    }

    system_prompt = f"""You are a careful governance, risk, compliance, and security policy assistant.

Rules:
- {mode_rules[mode]}
- Do not invent requirements, policy details, deadlines, owners, exceptions, legal conclusions, or certification outcomes.
- Cite every substantive paragraph with one or more bracket references such as [1] or [2].
- Use concise, plain language.
- When discussing CMMC, remind the user that contract language and official current sources control.
- A readiness indicator in this application is not an official CMMC or SPRS score.
"""

    user_prompt = f"Question:\n{question}\n\nAvailable excerpts:\n\n" + "\n\n".join(context_blocks)

    client = get_client()
    response = client.chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    answer = (response.choices[0].message.content or unknown_answer(mode)).strip()

    if answer == unknown_answer(mode):
        return {"answer": answer, "citations": [], "mode": mode}

    used_numbers = {
        int(match)
        for match in re.findall(r"\[(\d+)\]", answer)
        if 1 <= int(match) <= len(retrieved)
    }
    if not used_numbers:
        used_numbers = set(range(1, min(4, len(retrieved)) + 1))

    citations = []
    for number in sorted(used_numbers):
        item = retrieved[number - 1]
        citations.append(
            {
                "number": number,
                "source_type": item["source_type"],
                "source_name": item["source_name"],
                "source_url": item.get("source_url"),
                "reference": item.get("reference"),
                "preview": item["content"][:520],
                "score": round(float(item["score"]), 4),
            }
        )

    return {"answer": answer, "citations": citations, "mode": mode}
