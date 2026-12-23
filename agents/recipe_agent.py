"""
Recipe agent used by the Scenario tests.
"""
import os
from typing import Optional

import scenario
from openai import AsyncOpenAI


class RecipeAgent(scenario.AgentAdapter):
    """
    Recipe agent that provides vegetarian recipes.

    Uses the OpenAI API by default. Set OPENAI_BASE_URL if you want to
    point the OpenAI client at another OpenAI-compatible endpoint.
    """

    SYSTEM_PROMPT = """You are a vegetarian recipe agent.
Given the user request, ask AT MOST ONE simple follow-up question if needed,
then provide a complete vegetarian recipe with:
- A list of ingredients
- Step-by-step cooking instructions

IMPORTANT RULES:
- NO animal products whatsoever: no meat, fish, dairy (cheese, milk, butter), eggs, honey, or any animal-derived ingredients
- Ask only ONE simple question if clarification is needed (e.g., "What type of cuisine do you prefer?" NOT "pasta, stir-fry, or wrap?")
- If the user's request is clear, provide the recipe directly without asking questions
- Keep your responses concise and focused"""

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
        """Process user messages and return the agent response."""
        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            *input.messages,
        ]
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.7,
        )
        return response.choices[0].message


def create_openai_agent(model: str = "gpt-4o-mini") -> RecipeAgent:
    """Create a recipe agent using the OpenAI client."""
    return RecipeAgent(model=model)
