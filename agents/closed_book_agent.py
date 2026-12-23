"""
Closed-book baseline agent for comparison.

Answers weather/climate ML questions from memory, without retrieval, so
it should not produce [S#] citations. Used to check that the grounded
agent's citations come from retrieval rather than the model inventing
them.
"""
import os
from typing import Optional

import scenario
from openai import AsyncOpenAI


class ClosedBookAgent(scenario.AgentAdapter):
    """Answers questions about ML for weather and climate without a corpus."""

    SYSTEM_PROMPT = """You answer questions about machine learning for weather and climate from your own knowledge.

RULES:
- Answer directly from what you know.
- Do NOT cite passages or reference ids such as [S1].
- Do not claim to have consulted a corpus or retrieved documents.
- If you are unsure, say so plainly rather than guessing."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.model = model

        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        base_url = base_url or os.getenv("OPENAI_BASE_URL") or None
        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = AsyncOpenAI(**kwargs)

    async def call(self, input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        """Answer the latest question without retrieving from a corpus."""
        query = input.last_new_user_message_str()
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ]
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.0,
        )
        return response.choices[0].message


def create_closed_book_agent(model: str = "gpt-4o-mini") -> ClosedBookAgent:
    """Create a closed-book baseline agent using the OpenAI client."""
    return ClosedBookAgent(model=model)
