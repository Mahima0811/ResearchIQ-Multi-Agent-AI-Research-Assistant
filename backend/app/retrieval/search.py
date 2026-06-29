import hashlib
import json
import math
import re

from app.core.config import settings
from app.db.database import get_db
from app.schemas.research import SourceEvidence


def rank_evidence(evidence: list[SourceEvidence]) -> list[SourceEvidence]:
    return sorted(evidence, key=lambda item: item.score or 0.0, reverse=True)


def embed_text(text: str, dimensions: int = 256) -> str:
    vector = [0.0] * dimensions
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9]+", text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "big") % dimensions
        weight = 1.0 + min(len(token), 12) / 12
        vector[index] += weight

    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return json.dumps([round(value / norm, 6) for value in vector])


def semantic_search(query: str, limit: int | None = None) -> list[SourceEvidence]:
    query_vector = json.loads(embed_text(query))
    limit = limit or settings.max_retrieval_chunks
    results: list[SourceEvidence] = []

    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT chunks.id, chunks.text, chunks.embedding, chunks.page,
                   documents.id AS document_id, documents.filename, documents.source_type
            FROM chunks
            JOIN documents ON documents.id = chunks.document_id
            WHERE documents.status = 'indexed'
            """
        ).fetchall()

    for row in rows:
        chunk_vector = json.loads(row["embedding"])
        score = cosine_similarity(query_vector, chunk_vector)
        # Retrieve only relevant chunks (score > 0.20)
        if score <= 0.20:
            continue
            
        relevance_val = max(1, min(99, round(45 + score * 65)))
        results.append(
            SourceEvidence(
                source=row["filename"],
                source_type=f"Local {row['source_type']}",
                relevance=relevance_val,
                confidence=relevance_val,
                excerpt=row["text"],
                document_id=row["document_id"],
                page=row["page"] or 1,
                score=round(score, 4),
            )
        )

    # Rank by similarity score descending
    results = sorted(results, key=lambda item: item.score or 0.0, reverse=True)

    # Remove duplicate chunks (by whitespace-normalized excerpt)
    seen = set()
    unique_results = []
    for item in results:
        norm = " ".join(item.excerpt.strip().lower().split())
        if norm not in seen:
            seen.add(norm)
            unique_results.append(item)

    return unique_results[:limit]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))

