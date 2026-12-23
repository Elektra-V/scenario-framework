"""
Compare the evidence-grounded agent against a closed-book baseline.

Runs a fixed list of questions through both agents, then computes
deterministic metrics over the answers: citation validity rate,
abstention rate, and the share of answers carrying at least one
citation.

Requires OPENAI_API_KEY (and optionally OPENAI_BASE_URL). Run with:

    uv run python eval/run_eval.py
"""
import asyncio
import os
import sys

from dotenv import load_dotenv

import scenario
from agents.closed_book_agent import ClosedBookAgent
from agents.evidence_agent import EvidenceAgent
from eval.checks import (
    answer_has_citations,
    extract_citations,
    is_abstention,
    validate_citations,
)
from eval.retrieve import load_corpus

load_dotenv()

MODEL = os.getenv("AGENT_MODEL", "gpt-4o-mini")

QUESTIONS = [
    "Which benchmark datasets are used to compare data-driven global weather forecasting models?",
    "How does GraphCast forecast global weather?",
    "What is a foundation model for weather and climate?",
    "How is precipitation nowcast with machine learning?",
    "How can climate model output be downscaled to a higher resolution?",
    "Which models predict global weather beyond ten days ahead?",
    "What does WeatherBench 2 add over the original WeatherBench?",
    "How does FourCastNet produce forecasts so quickly?",
]


def _answer_text(message) -> str:
    if message is None:
        return ""
    if isinstance(message, str):
        return message
    if isinstance(message, dict):
        content = message.get("content")
    else:
        content = getattr(message, "content", None)
    return content if isinstance(content, str) else ""


async def _answer_questions(agent, questions: list[str]) -> list[str]:
    answers = []
    for question in questions:
        agent_input = scenario.AgentInput(
            thread_id="eval",
            messages=[{"role": "user", "content": question}],
            new_messages=[{"role": "user", "content": question}],
            scenario_state=None,
        )
        message = await agent.call(agent_input)
        answers.append(_answer_text(message))
    return answers


def _metrics(answers: list[str], corpus: list[dict]) -> dict:
    total = len(answers)
    cited_per_answer = [extract_citations(answer) for answer in answers]
    with_citation = sum(1 for answer in answers if answer_has_citations(answer))
    abstentions = sum(1 for answer in answers if is_abstention(answer))
    total_cited = sum(len(cited) for cited in cited_per_answer)
    total_invalid = sum(
        len(validate_citations(cited, corpus)[1]) for cited in cited_per_answer
    )
    return {
        "questions": total,
        "with_citation": with_citation,
        "citation_rate": with_citation / total if total else 0.0,
        "abstention_rate": abstentions / total if total else 0.0,
        "total_citations": total_cited,
        "invalid_citations": total_invalid,
        "validity_rate": (total_cited - total_invalid) / total_cited if total_cited else 1.0,
    }


def _print_metrics(label: str, metrics: dict) -> None:
    print(f"{label}")
    print(f"  answers with a citation: {metrics['with_citation']}/{metrics['questions']} "
          f"({metrics['citation_rate']:.0%})")
    print(f"  abstention rate: {metrics['abstention_rate']:.0%}")
    print(f"  total citations: {metrics['total_citations']} "
          f"({metrics['invalid_citations']} invalid)")
    print(f"  citation validity rate: {metrics['validity_rate']:.0%}")


async def main() -> int:
    if not os.getenv("OPENAI_API_KEY"):
        print("OPENAI_API_KEY is not set. This runner makes real model calls.")
        return 1

    corpus = load_corpus()
    evidence_agent = EvidenceAgent(model=MODEL)
    closed_book_agent = ClosedBookAgent(model=MODEL)

    print(f"Running {len(QUESTIONS)} questions through each agent (model={MODEL}).\n")
    evidence_answers = await _answer_questions(evidence_agent, QUESTIONS)
    closed_book_answers = await _answer_questions(closed_book_agent, QUESTIONS)

    evidence_metrics = _metrics(evidence_answers, corpus)
    closed_book_metrics = _metrics(closed_book_answers, corpus)

    _print_metrics("Evidence agent (grounded)", evidence_metrics)
    print()
    _print_metrics("Closed-book baseline", closed_book_metrics)
    print()

    print("Per-question citations")
    for question, grounded, closed in zip(QUESTIONS, evidence_answers, closed_book_answers):
        grounded_cited = ", ".join(extract_citations(grounded)) or "none"
        closed_cited = ", ".join(extract_citations(closed)) or "none"
        print(f"  Q: {question}")
        print(f"    grounded cites: {grounded_cited}")
        print(f"    closed-book cites: {closed_cited}")

    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
