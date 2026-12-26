
from __future__ import annotations

from pathlib import Path

import numpy as np
import pymupdf
from sentence_transformers import SentenceTransformer


POLICY_DIR = Path("data/policies")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None
_policy_chunks = None
_policy_embeddings = None


def get_model():
    global _model

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def chunk_text(text: str, chunk_size: int = 1000,
               overlap: int = 150) -> list[str]:
    """Split policy text into overlapping chunks."""

    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end].strip())

        if end == len(text):
            break

        start = end - overlap

    return chunks


def load_policy_documents() -> list[dict]:
    """Extract policy text while retaining PDF page references."""

    documents = []

    for pdf_path in sorted(POLICY_DIR.glob("*.pdf")):
        with pymupdf.open(pdf_path) as pdf:
            for page_number, page in enumerate(pdf, start=1):
                text = page.get_text("text").strip()

                for chunk in chunk_text(text):
                    documents.append({
                        "policy": pdf_path.stem,
                        "source_file": pdf_path.name,
                        "page": page_number,
                        "text": chunk,
                    })

    return documents


def build_policy_index():
    """Build and cache the policy embedding index."""

    global _policy_chunks, _policy_embeddings

    if _policy_chunks is not None:
        return

    _policy_chunks = load_policy_documents()

    if not _policy_chunks:
        raise ValueError(
            "No policy text found. Check the policy PDFs."
        )

    texts = [item["text"] for item in _policy_chunks]

    _policy_embeddings = get_model().encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True,
    )


def search_policy(
    query: str,
    top_k: int = 5,
    policy_filter: str | None = None,
) -> list[dict]:
    if not query or not query.strip():
        return []

    build_policy_index()

    query_embedding = get_model().encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True,
    )[0]

    scores = np.dot(_policy_embeddings, query_embedding)

    candidate_indices = [
        i for i, item in enumerate(_policy_chunks)
        if policy_filter is None or item["policy"] == policy_filter
    ]

    best_indices = sorted(
        candidate_indices,
        key=lambda i: scores[i],
        reverse=True,
    )[:top_k]

    results = []
    for index in best_indices:
        item = _policy_chunks[index].copy()
        item["score"] = round(float(scores[index]), 4)
        results.append(item)

    return results