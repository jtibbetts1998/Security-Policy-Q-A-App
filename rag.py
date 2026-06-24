from __future__ import annotations

import re
from typing import Any

import numpy as np
from openai import OpenAI

from app.config import OPENAI_CHAT_MODEL, OPENAI_EMBEDDING_MODEL, UNKNOWN_ANSWER

client = OpenAI()


def chunk_text(text: str, source: str, chunk_size: int = 1000, overlap: int = 180) -> list[dict[str, Any]]:
    normalized = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not normalized:
        return []

    chunks: list[dict[str, Any]] = []
    start = 0
    chunk_number = 1

    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))
        chunk = normalized[start:end].strip()

        if chunk:
            chunks.append({
                "source": source,
                "chunk_id": chunk_number,
                "text": chunk,
            })

        if end == len(normalized):
            break

        start = max(0, end - overlap)
        chunk_number += 1

    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    response = client.embeddings.create(
        model=OPENAI_EMBEDDING_MODEL,
        input=texts,
    )

    return [item.embedding for item in response.data]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va = np.array(a, dtype=float)
    vb = np.array(b, dtype=float)

    denominator = np.linalg.norm(va) * np.linalg.norm(vb)

    if denominator == 0:
        return 0.0

    return float(np.dot(va, vb) / denominator)


def retrieve(question: str, index: list[dict[str, Any]], top_k: int = 6) -> list[dict[str, Any]]:
    if not index:
        return []

    question_embedding = embed_texts([question])[0]

    scored_chunks = []
    for item in index:
        score = cosine_similarity(question_embedding, item["embedding"])
        scored_chunks.append({**item, "score": score})

    scored_chunks.sort(key=lambda item: item["score"], reverse=True)
    return scored_chunks[:top_k]


def answer_question(question: str, retrieved_chunks: list[dict[str, Any]]) -> dict[str, Any]:
    if not retrieved_chunks:
        return {
            "answer": UNKNOWN_ANSWER,
            "citations": [],
        }

    context = "\n\n".join(
        f"[Source: {chunk['source']} | Chunk: {chunk['chunk_id']}]\n{chunk['text']}"
        for chunk in retrieved_chunks
    )

    system_prompt = f"""You are a security policy Q&A assistant.

You must follow these rules:
- Answer only from the provided document excerpts.
- Do not use outside knowledge.
- Do not infer policy details that are not clearly supported.
- Do not invent names, timelines, requirements, exceptions, or procedures.
- If the answer is not clearly supported by the excerpts, reply exactly:
{UNKNOWN_ANSWER}
- Include source references in your answer using this format: [Source: filename | Chunk: number].
- Keep answers concise and practical.
"""

    user_prompt = f"""Question:
{question}

Uploaded document excerpts:
{context}
"""

    response = client.chat.completions.create(
        model=OPENAI_CHAT_MODEL,
        temperature=0,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    answer = response.choices[0].message.content or UNKNOWN_ANSWER

    citations = [
        {
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"],
            "score": round(float(chunk["score"]), 4),
            "preview": chunk["text"][:500],
        }
        for chunk in retrieved_chunks
    ]

    return {
        "answer": answer,
        "citations": citations,
    }
