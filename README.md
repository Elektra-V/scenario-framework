# Scenario tests for two agents

I built this to test small prompt-based agents end to end, and it now
holds two of them. The first is the original recipe agent, a behavioural
demo: it should give a vegetarian recipe without interrogating the user.
The second is an evidence-grounded agent for weather and climate ML
questions, which retrieves from a tiny local corpus and cites what it
used. The two suites sit next to each other but test different things.

## Two suites

The recipe agent tests (`tests/test_recipe_scenario.py`) are about
behaviour: does the agent produce ingredients, steps, and no meat, and
does it ask at most one follow-up question. The judge watches a simulated
conversation and checks a list of criteria.

The evidence agent tests (`tests/test_evidence_agent.py`) are about
grounding. The agent retrieves a few passages, answers with `[S#]`
citations, and abstains when nothing relevant comes back. There is a
closed-book baseline that answers the same questions from memory, so I
can tell whether citations come from retrieval or from the model making
things up.

## How it works

Here is the shape of it. A question goes in and both agents answer it.
My grounded agent retrieves a few passages from the corpus and cites
them as `[S#]`, or abstains when retrieval comes back empty. The
closed-book baseline answers from memory and cites nothing. Both answers
then go through the deterministic checks and the judge, which decide
pass or fail together.

```mermaid
flowchart TD
    Q[question] --> EA[EvidenceAgent]
    Q --> CB[ClosedBookAgent baseline]

    C[(corpus passages)] --> R[lexical retrieval]
    R --> EA

    EA --> A["answer with [S#] citations<br/>or abstain"]
    CB --> B["answer from memory<br/>no retrieval"]

    A --> CH["deterministic checks<br/>citation validity, abstention"]
    B --> CH

    CH --> J[LLM judge]
    J --> V[pass / fail]
```

The deterministic checks are a short pipeline over the answer text:

```mermaid
flowchart TD
    A[agent answer text] --> E["extract [S#] citations"]
    A --> D[detect abstention]
    E --> V[validate ids against corpus]
    V --> R[verdict]
    D --> R
```

## Why deterministic checks alongside the judge

A language-model judge is good at "does this answer make sense" and
awful at "is this citation real". It will happily wave through a
confident `[S7]` that points at nothing. So each evidence scenario runs
the judge first, then runs plain functions from `eval/checks.py` over the
agent's actual text: parse the `[S#]` tokens, check each one exists in
the corpus, and detect abstention. Those checks are deterministic, free,
and run offline. The judge covers the open-ended behaviour; the checks
pin down the parts that need to be exact.

## The corpus

`data/passages.json` holds twelve short passages about ML for weather and
climate: data-driven forecasting benchmarks (WeatherBench and
WeatherBench 2), global forecast models (FourCastNet, Pangu-Weather,
GraphCast, FengWu), foundation models (ClimaX, Prithvi WxC), precipitation
nowcasting (MetNet and MetNet-2), and downscaling (DeepSD and
hard-constrained downscaling). Each passage is a two-to-three sentence
summary I wrote in my own words, with the source arXiv id. It is a small,
curated set, not a real knowledge base.

## Quick start

You need Python 3.11+ and [uv](https://github.com/astral-sh/uv).

```
./setup.sh
```

Or manually:

```
cp .env.example .env
# edit .env and put in your OpenAI key
uv sync
```

## Running the tests

The offline tests (retrieval and checks) need no key and no network:

```
uv run pytest -m "not scenario"
```

The scenario tests make real model calls and cost money. Run them with a
key set in `.env`:

```
uv run pytest -m scenario
```

Or run everything at once with `uv run pytest`.

## Comparing the two agents

The eval runner sends the same eight questions through the grounded agent
and the closed-book baseline, then prints citation validity, abstention
rate, and the share of answers with a citation:

```
uv run python eval/run_eval.py
```

This also needs `OPENAI_API_KEY` and makes real calls.

## Configuration

Everything is read from the environment or a `.env` file:

- `OPENAI_API_KEY` - required for the scenario tests and the eval runner.
- `OPENAI_BASE_URL` - optional. Defaults to the OpenAI API; set it to use
  another OpenAI-compatible endpoint.
- `AGENT_MODEL` - optional, default `gpt-4o-mini`. The agent under test.
- `USER_SIMULATOR_MODEL` - optional, default `gpt-4o-mini`.
- `JUDGE_MODEL` - optional, default `gpt-4o`. I use a stronger model here
  because the judging is the part that needs to be right.
- `LANGWATCH_API_KEY` and `LANGWATCH_ENDPOINT` - optional. With a key set,
  Scenario sends runs to LangWatch for later review; without one, runs stay
  local and the logging is switched off.

## Files

```
agents/recipe_agent.py        the original recipe agent (unchanged)
agents/evidence_agent.py      grounded agent with retrieval and citations
agents/closed_book_agent.py   baseline that answers without retrieval
eval/retrieve.py              lexical retrieval over the corpus
eval/checks.py                citation parsing, validity, abstention
eval/run_eval.py              grounded-vs-closed-book comparison runner
data/passages.json            the weather/climate passage corpus
tests/test_recipe_scenario.py the recipe behavioural scenarios
tests/test_evidence_agent.py  the evidence scenarios with post-checks
tests/test_retrieve.py        offline retrieval tests
tests/test_checks.py          offline check tests
run_scenario.py               run one recipe scenario outside pytest
list_models.py                list models available to your key
```

## Limitations

The corpus is tiny and hand-picked, so the grounded agent can only speak
about a narrow slice of weather and climate ML. The retrieval is plain
lexical token overlap, a stand-in for real embeddings or a vector index;
it will miss paraphrases and pick up false matches on shared words. The
language-model judge is non-deterministic, so a scenario can pass one run
and fail the next even when nothing changed. And the closed-book baseline
is only meaningful relative to this corpus: its "no citations" property
is enforced by a system prompt, which a model can still ignore. The
deterministic checks keep the citation claims honest, but they do not
make the underlying answers correct.
