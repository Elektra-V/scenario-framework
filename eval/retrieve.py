"""
Deterministic lexical retrieval over a small passage corpus.

No models, no network. This exists so the retrieval step behaves the
same every run and can be unit tested offline. It is a stand-in for
real embeddings or a vector index, not a replacement for them.
"""
import json
import re
from pathlib import Path
from typing import Optional

_DEFAULT_CORPUS = Path(__file__).resolve().parents[1] / "data" / "passages.json"


def tokenize(text: str) -> list[str]:
    """Lowercase and split a string into alphanumeric tokens."""
    return re.findall(r"[a-z0-9]+", text.lower())


def score(query: str, passage: dict) -> float:
    """Overlap score between a query and a single passage.

    Tokens matched in the title count double, on the assumption that a
    title carries more signal than the summary text.
    """
    query_tokens = set(tokenize(query))
    if not query_tokens:
        return 0.0
    title_tokens = set(tokenize(passage.get("title", "")))
    text_tokens = set(tokenize(passage.get("text", "")))
    title_overlap = len(query_tokens & title_tokens)
    text_overlap = len(query_tokens & text_tokens)
    return 2.0 * title_overlap + text_overlap


def retrieve(query: str, corpus: list[dict], top_k: int = 3) -> list[dict]:
    """Return up to ``top_k`` passages ranked by lexical overlap.

    Passages with no overlap at all are dropped, so an empty result means
    "nothing relevant" and the caller can abstain.
    """
    scored = [(score(query, passage), passage) for passage in corpus]
    scored = [(s, p) for s, p in scored if s > 0]
    scored.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return [passage for _, passage in scored[:top_k]]


def load_corpus(path: Optional[str] = None) -> list[dict]:
    """Load the passage corpus from ``data/passages.json`` (or a given path)."""
    corpus_path = Path(path) if path else _DEFAULT_CORPUS
    with open(corpus_path, encoding="utf-8") as handle:
        return json.load(handle)
