"""
Offline tests for the deterministic retriever.

No API key and no network needed: these test pure lexical scoring.
"""
from eval.retrieve import load_corpus, retrieve, score, tokenize

CORPUS = [
    {
        "id": "S1",
        "title": "WeatherBench",
        "text": "A benchmark for data-driven weather forecasting.",
    },
    {
        "id": "S2",
        "title": "GraphCast",
        "text": "A graph neural network for global weather forecasting.",
    },
    {
        "id": "S3",
        "title": "DeepSD",
        "text": "Super-resolution downscaling of climate projections.",
    },
]


def test_tokenize_lowercases_and_splits():
    assert tokenize("GraphCast, WEATHER!") == ["graphcast", "weather"]


def test_score_weights_title_tokens_double():
    passage = {"id": "S1", "title": "downscaling methods", "text": "other content"}
    assert score("downscaling", passage) == 2.0


def test_score_weights_text_tokens_once():
    passage = {"id": "S1", "title": "title here", "text": "talking about downscaling"}
    assert score("downscaling", passage) == 1.0


def test_retrieve_ranks_by_overlap():
    results = retrieve("graph neural network weather", CORPUS, top_k=2)
    assert [p["id"] for p in results] == ["S2", "S1"]


def test_retrieve_drops_zero_overlap():
    assert retrieve("quasar redshift", CORPUS, top_k=3) == []


def test_retrieve_respects_top_k():
    results = retrieve("weather", CORPUS, top_k=1)
    assert len(results) == 1
    assert results[0]["id"] == "S1"


def test_load_corpus_has_expected_shape():
    corpus = load_corpus()
    assert len(corpus) >= 10
    ids = []
    for passage in corpus:
        assert set(passage) == {"id", "title", "source", "text"}
        assert passage["id"].startswith("S")
        assert passage["source"].startswith("arXiv:")
        assert passage["text"].strip()
        ids.append(passage["id"])
    assert len(ids) == len(set(ids)), "corpus ids should be unique"
