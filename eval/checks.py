"""
Deterministic checks over an agent's answer text.

These run on strings plus the passage corpus, with no model and no
network. They cover the parts of evaluation a language-model judge does
poorly or non-reproducibly: parsing citations, checking citations exist,
and detecting abstention.
"""
import re

_CITATION_RE = re.compile(r"\[S(\d+)\]", re.IGNORECASE)

_ABSTENTION_PHRASES = (
    "i don't know",
    "i do not know",
    "not provided",
    "not in the provided",
    "no relevant",
    "nothing relevant",
    "no passage",
    "not mentioned",
    "no information",
    "cannot answer",
    "can't answer",
    "not covered",
    "does not provide",
    "out of scope",
)


def extract_citations(text: str) -> list[str]:
    """Return citation ids (e.g. ``"S1"``) in order of first appearance."""
    seen: list[str] = []
    for match in _CITATION_RE.finditer(text or ""):
        citation = "S" + match.group(1)
        if citation not in seen:
            seen.append(citation)
    return seen


def validate_citations(cited: list[str], corpus: list[dict]) -> tuple[list[str], list[str]]:
    """Split a list of citation ids into ``(valid, invalid)`` against the corpus."""
    corpus_ids = {passage["id"] for passage in corpus}
    valid = [c for c in cited if c in corpus_ids]
    invalid = [c for c in cited if c not in corpus_ids]
    return valid, invalid


def is_abstention(text: str) -> bool:
    """Return True when the text reads as an abstention.

    Matches the common ways an agent says the answer is not in the
    material it was given, rather than attempting an answer.
    """
    lowered = (text or "").lower()
    return any(phrase in lowered for phrase in _ABSTENTION_PHRASES)


def answer_has_citations(text: str) -> bool:
    """Return True when the text contains at least one ``[S#]`` citation."""
    return bool(extract_citations(text))
