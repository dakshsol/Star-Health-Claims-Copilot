
from __future__ import annotations

import re
from pathlib import Path

import pymupdf


# Resolve the policy directory relative to the project root.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICY_DIR = PROJECT_ROOT / "data" / "policies"

_policy_chunks = None

STOP_WORDS = {
    "the", "and", "for", "with", "from", "this", "that",
    "are", "was", "were", "has", "have", "had", "into",
    "your", "their", "will", "shall", "can", "may",
    "not", "all", "any", "per", "its", "you"
}


def tokenize(text: str) -> set[str]:
    """Normalize text into searchable keywords."""
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())

    return {
        word for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[str]:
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

    if not POLICY_DIR.exists():
        raise FileNotFoundError(
            f"Policy directory not found: {POLICY_DIR}"
        )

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
    """Load and cache policy text for keyword retrieval."""

    global _policy_chunks

    if _policy_chunks is None:
        _policy_chunks = load_policy_documents()

        if not _policy_chunks:
            raise ValueError(
                "No policy text found in the policy PDFs."
            )

    return _policy_chunks


def search_policy(
    query: str,
    top_k: int = 5,
    policy_filter: str | None = None,
) -> list[dict]:
    """Retrieve relevant policy passages using keyword matching."""

    if not query or not query.strip():
        return []

    chunks = build_policy_index()
    query_terms = tokenize(query)

    if not query_terms:
        return []

    results = []

    for item in chunks:
        if (
            policy_filter is not None
            and item["policy"] != policy_filter
        ):
            continue

        text_terms = tokenize(item["text"])
        matched_terms = query_terms.intersection(text_terms)

        if not matched_terms:
            continue

        # Normalized keyword overlap score.
        score = len(matched_terms) / len(query_terms)

        result = item.copy()
        result["score"] = round(score, 4)
        result["matched_terms"] = sorted(matched_terms)

        results.append(result)

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return results[:max(0, top_k)]
