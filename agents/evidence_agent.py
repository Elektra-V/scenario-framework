"""
Evidence-grounded agent for weather/climate ML questions.

Retrieves passages from the local corpus, then answers with explicit
[S#] citations, and abstains when nothing relevant is retrieved.
"""
import os
from typing import Optional

import scenario
from openai import AsyncOpenAI

from eval.retrieve import load_corpus, retrieve


class EvidenceAgent(scenario.AgentAdapter):
    """
    Answers questions about ML for weather and climate, grounded in a
    small local passage corpus.

    Uses the OpenAI API by default. Set OPENAI_BASE_URL to point the
    client at another OpenAI-compatible endpoint.
    """

    SYSTEM_PROMPT = """You answer questions about machine learning for weather and climate.

You are given a set of passages retrieved from a small reference corpus.
Each passage has an id such as [S1], a title, and a short summary.

RULES:
- Answer using only the information in the provided passages.
- Cite every passage you rely on with its id in square brackets, like [S1].
- If the provided passages do not contain the answer, say clearly that the answer is not provided in the material, and do not guess.
- Keep answers short and factual."""

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        corpus: Optional[list[dict]] = None,
        top_k: int = 3,
    ):
        self.model = model
        self.corpus = corpus if corpus is not None else load_corpus()
        self.top_k = top_k

        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")

        base_url = base_url or os.getenv("OPENAI_BASE_URL") or None
        kwargs = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        self.client = AsyncOpenAI(**kwargs)

    @staticmethod
    def _format_passages(passages: list[dict]) -> str:
        lines = []
        for passage in passages:
            lines.append(f"[{passage['id']}] {passage['title']}: {passage['text']}")
        return "\n".join(lines)

    async def call(self, input: scenario.AgentInput) -> scenario.AgentReturnTypes:
        """Retrieve passages for the latest question, then answer with citations."""
        query = input.last_new_user_message_str()
        passages = retrieve(query, self.corpus, top_k=self.top_k)

        if passages:
            context = "Relevant passages:\n" + self._format_passages(passages)
        else:
            context = "No relevant passages were retrieved for this question."

        messages = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": f"{context}\n\nQuestion: {query}"},
        ]
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.0,
        )
        return response.choices[0].message


def create_evidence_agent(model: str = "gpt-4o-mini") -> EvidenceAgent:
    """Create an evidence-grounded agent using the OpenAI client."""
    return EvidenceAgent(model=model)
