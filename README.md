# Scenario tests for a recipe agent

I built this to test a small recipe-suggestion agent end to end.
Prompt-based agents tend to regress quietly: you tweak the system
prompt, and suddenly the agent asks five follow-up questions, or
forgets the ingredients list, and nothing obvious breaks until a
real user notices. Scenario (from LangWatch) lets me describe the
behaviour I care about and have a model judge whether a simulated
conversation actually met it.

So this repo is mostly a test harness around one deliberately
simple agent. The agent is supposed to give a vegetarian recipe
quickly, with ingredients and steps, and not interrogate the user
first.

## How the test works

Each test in `tests/test_recipe_scenario.py` sets up three roles:

- a user simulator, given a short situation such as "it's Saturday
  evening, I'm hungry and tired, and I don't want to order food"
- the recipe agent under test
- a judge, given a list of criteria

The simulator and the agent talk for up to a few turns. Afterwards
the judge checks the criteria: at most two follow-up questions, a
recipe was actually generated, it has ingredients and step-by-step
instructions, and nothing in it is meat or other animal products.
There are five tests covering follow-ups, a specific cuisine,
dietary restrictions, and a time constraint, all sharing the same
basic criteria.

## Quick start

You need Python 3.11+ and [uv](https://github.com/astral-sh/uv).
`setup.sh` installs uv if you don't have it, installs the
dependencies, and copies `.env.example` to `.env`.

```
./setup.sh
```

Or do it manually:

```
cp .env.example .env
# edit .env and put in your OpenAI key
uv sync
```

Then run the tests:

```
uv run pytest
```

A couple of other things you can run:

```
uv run python run_scenario.py   # one scenario, with printed output
uv run python list_models.py    # models your key can see
```

## Files

```
agents/recipe_agent.py        the agent under test
tests/test_recipe_scenario.py the Scenario tests
run_scenario.py               run one scenario outside pytest, for debugging
list_models.py                list models available to your key
main.py                       placeholder entry point from uv init
setup.sh                      installs uv and the dependencies
pyproject.toml                dependencies and pytest config
.env.example                  config template, copy to .env
```

## Configuration

Everything is read from the environment or a `.env` file:

- `OPENAI_API_KEY` - required. Your key.
- `OPENAI_BASE_URL` - optional. Defaults to the OpenAI API. Set it
  if you want to use another OpenAI-compatible endpoint.
- `AGENT_MODEL` - optional, default `gpt-4o-mini`. The agent under test.
- `USER_SIMULATOR_MODEL` - optional, default `gpt-4o-mini`.
- `JUDGE_MODEL` - optional, default `gpt-4o`. I used a stronger model
  for the judge because the judging is the part that needs to be right.
- `LANGWATCH_API_KEY` and `LANGWATCH_ENDPOINT` - optional. If you set
  a LangWatch key, Scenario sends the simulated runs there so you can
  look at the transcripts. Without it the tests just run locally and
  the LangWatch logging is switched off.

## A note on cost

The tests need a real API key and they do make real calls: three
models talking to each other for a few turns per test. It's cheap,
a few cents at the default models, but it isn't free and it won't
run offline. If you only want to check that everything imports and
collects properly, `uv run pytest --collect-only` does that without
calling anything.

## Things I might do next

The criteria are currently the same five lines in every test, which
is fine for now but a bit repetitive. I'd also like a test where the
user changes their mind mid-conversation, since that's where agents
tend to cop out and just repeat the first recipe.
