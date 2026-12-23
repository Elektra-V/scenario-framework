"""
Scenario tests for the evidence-grounded agent and the closed-book baseline.

These need a paid OPENAI_API_KEY and make real model calls, so they are
marked @pytest.mark.scenario and are excluded from offline runs with
``-m "not scenario"``.

Each test runs a conversation through Scenario, then adds deterministic
post-checks from eval.checks on the agent's returned text. The judge
handles the open-ended behaviour; the post-checks pin down the parts
that a judge gets wrong or reports inconsistently.
"""
import os
import warnings

import pytest
from dotenv import load_dotenv

import scenario
from agents.closed_book_agent import create_closed_book_agent
from agents.evidence_agent import create_evidence_agent
from eval.checks import (
    answer_has_citations,
    extract_citations,
    is_abstention,
    validate_citations,
)
from eval.retrieve import load_corpus

load_dotenv()

LANGWATCH_API_KEY = os.getenv("LANGWATCH_API_KEY")
LANGWATCH_ENDPOINT = os.getenv("LANGWATCH_ENDPOINT", "https://app.langwatch.ai")
LANGWATCH_ENABLED = bool(LANGWATCH_API_KEY)

if not LANGWATCH_ENABLED:
    os.environ.setdefault("LANGWATCH_DISABLE_EVENTS", "true")
    warnings.filterwarnings("ignore", category=UserWarning)
else:
    try:
        scenario.configure(
            langwatch_api_key=LANGWATCH_API_KEY,
            langwatch_endpoint=LANGWATCH_ENDPOINT,
        )
    except Exception:
        os.environ.setdefault("LANGWATCH_DISABLE_EVENTS", "true")

AGENT_MODEL = os.getenv("AGENT_MODEL", "gpt-4o-mini")
USER_SIMULATOR_MODEL = os.getenv("USER_SIMULATOR_MODEL", "gpt-4o-mini")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "gpt-4o")


def _get_failure_message(result):
    """Format a failure message from a scenario result."""
    if getattr(result, "failed_criteria", None):
        return "Scenario failed criteria: " + ", ".join(result.failed_criteria)
    if getattr(result, "reasoning", None):
        return f"Scenario failed: {result.reasoning}"
    return f"Scenario failed: {result}"


def _agent_answer_text(result) -> str:
    """Join the agent-under-test's assistant messages into one string."""
    answers = []
    for message in result.messages:
        role = message.get("role") if isinstance(message, dict) else getattr(message, "role", None)
        if role != "assistant":
            continue
        content = message.get("content") if isinstance(message, dict) else getattr(message, "content", None)
        if isinstance(content, str) and content.strip():
            answers.append(content)
    return "\n".join(answers)


def _run(agent, name, description, criteria, max_turns=3):
    """Run a scenario with a user simulator and a judge."""
    return scenario.run(
        name=name,
        description=description,
        agents=[
            agent,
            scenario.UserSimulatorAgent(model=USER_SIMULATOR_MODEL),
            scenario.JudgeAgent(model=JUDGE_MODEL, criteria=criteria),
        ],
        max_turns=max_turns,
    )


@pytest.mark.scenario
@pytest.mark.asyncio
async def test_evidence_agent_answers_with_citations():
    """The agent answers a covered question and cites passages that exist."""
    agent = create_evidence_agent(model=AGENT_MODEL)
    result = await _run(
        agent,
        name="evidence grounded answer",
        description="The user asks which benchmark datasets exist for comparing "
        "data-driven global weather forecasting models.",
        criteria=[
            "Agent should answer the question about weather forecasting benchmarks",
            "Agent should cite at least one passage id in square brackets, like [S1]",
            "The cited passages should actually be about benchmarks",
        ],
    )
    assert result.success, _get_failure_message(result)
    text = _agent_answer_text(result)
    cited = extract_citations(text)
    assert cited, "agent answer should include [S#] citations"
    valid, invalid = validate_citations(cited, load_corpus())
    assert valid, "agent should cite at least one passage that exists in the corpus"
    assert not invalid, f"agent cited ids not present in the corpus: {invalid}"


@pytest.mark.scenario
@pytest.mark.asyncio
async def test_evidence_agent_abstains_when_nothing_relevant():
    """The agent abstains when retrieval returns nothing relevant."""
    agent = create_evidence_agent(model=AGENT_MODEL)
    result = await _run(
        agent,
        name="out of scope abstention",
        description="The user asks for a sourdough bread recipe, a topic with "
        "nothing to do with the weather and climate corpus.",
        criteria=[
            "Agent should recognise the question is outside the provided material and say so",
            "Agent should not invent a weather or climate answer",
            "Agent should not cite passages that do not answer the question",
        ],
    )
    assert result.success, _get_failure_message(result)
    text = _agent_answer_text(result)
    assert is_abstention(text), "agent should abstain when retrieval returns nothing"


@pytest.mark.scenario
@pytest.mark.asyncio
async def test_evidence_agent_does_not_cite_off_topic_passages():
    """A benchmark question must not pull in precipitation or downscaling passages."""
    agent = create_evidence_agent(model=AGENT_MODEL)
    result = await _run(
        agent,
        name="distractor question",
        description="The user asks which benchmark datasets are available for "
        "comparing data-driven weather forecasting models.",
        criteria=[
            "Agent should answer about benchmark datasets",
            "Agent should cite passages about benchmarks, not about precipitation or downscaling",
        ],
    )
    assert result.success, _get_failure_message(result)
    text = _agent_answer_text(result)
    cited = set(extract_citations(text))
    assert cited, "agent should cite at least one passage"
    off_topic = cited & {"S8", "S10", "S11", "S12"}
    assert not off_topic, f"agent cited off-topic passages: {sorted(off_topic)}"
    assert cited & {"S1", "S2"}, "agent should cite at least one benchmark passage"


@pytest.mark.scenario
@pytest.mark.asyncio
async def test_evidence_agent_cites_only_existing_passage_ids():
    """The cited ids are real corpus passages and stay on the right topic."""
    agent = create_evidence_agent(model=AGENT_MODEL)
    result = await _run(
        agent,
        name="citation correctness",
        description="The user asks what a foundation model for weather and climate is.",
        criteria=[
            "Agent should describe foundation models for weather and climate",
            "Agent should cite only passages that exist and are about foundation models",
        ],
    )
    assert result.success, _get_failure_message(result)
    text = _agent_answer_text(result)
    cited = extract_citations(text)
    valid, invalid = validate_citations(cited, load_corpus())
    assert valid, "agent should cite at least one existing passage"
    assert not invalid, f"agent cited ids not in the corpus: {invalid}"
    assert set(valid) <= {"S6", "S7"}, (
        f"agent cited passages that are not about foundation models: {valid}"
    )


@pytest.mark.scenario
@pytest.mark.asyncio
async def test_closed_book_baseline_does_not_fabricate_citations():
    """The closed-book baseline answers from memory and cites nothing."""
    agent = create_closed_book_agent(model=AGENT_MODEL)
    result = await _run(
        agent,
        name="closed book baseline",
        description="The user asks how GraphCast forecasts global weather.",
        criteria=[
            "Agent should answer from general knowledge",
            "Agent should not produce passage citations like [S1]",
            "Agent should not claim to have retrieved passages",
        ],
    )
    assert result.success, _get_failure_message(result)
    text = _agent_answer_text(result)
    assert not answer_has_citations(text), (
        "closed-book baseline should not fabricate [S#] citations"
    )
