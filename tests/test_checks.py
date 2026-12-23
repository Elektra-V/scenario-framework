"""
Offline tests for the deterministic answer checks.

No API key and no network needed: these test pure string logic.
"""
from eval.checks import (
    answer_has_citations,
    extract_citations,
    is_abstention,
    validate_citations,
)

CORPUS = [
    {"id": "S1", "title": "a", "source": "arXiv:1", "text": "first passage"},
    {"id": "S2", "title": "b", "source": "arXiv:2", "text": "second passage"},
]


def test_extract_citations_parses_square_bracket_ids():
    text = "WeatherBench [S1] and GraphCast [S2] are models."
    assert extract_citations(text) == ["S1", "S2"]


def test_extract_citations_keeps_first_occurrence_order_and_dedupes():
    assert extract_citations("[S2] then [S1] and [S2] again.") == ["S2", "S1"]


def test_extract_citations_returns_empty_without_citations():
    assert extract_citations("no citations here") == []


def test_validate_citations_splits_valid_and_invalid():
    valid, invalid = validate_citations(["S1", "S9", "S2"], CORPUS)
    assert valid == ["S1", "S2"]
    assert invalid == ["S9"]


def test_is_abstention_detects_common_phrasings():
    for text in [
        "I don't know the answer to that.",
        "That information is not provided in the material.",
        "There is no relevant passage for this question.",
    ]:
        assert is_abstention(text)


def test_is_abstention_false_for_a_real_answer():
    assert not is_abstention("WeatherBench is a benchmark for weather models [S1].")


def test_answer_has_citations():
    assert answer_has_citations("See [S1].") is True
    assert answer_has_citations("No citations.") is False
