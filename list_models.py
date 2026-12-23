"""
List the models available to your API key.

Reads OPENAI_API_KEY and, optionally, OPENAI_BASE_URL from the
environment (or a .env file). Without OPENAI_BASE_URL this talks to
the OpenAI API; set it to use another OpenAI-compatible endpoint.
"""
import asyncio
import os
import sys

from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

BASE_URL = os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1"
API_KEY = os.getenv("OPENAI_API_KEY")


async def list_models(client: AsyncOpenAI):
    """Print every model id returned by the models endpoint."""
    models = await client.models.list()
    if not models.data:
        print("No models returned by the models endpoint.")
        return
    print(f"\nFound {len(models.data)} model(s):\n")
    for model in models.data:
        print(f"  {model.id}")


async def test_model_access(client: AsyncOpenAI, model_name: str):
    """Send a tiny chat completion to check one model works."""
    print(f"\nTesting access to model: {model_name}")
    try:
        response = await client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": "Say 'test'"}],
            max_tokens=5,
        )
        print(f"  Success! Response: {response.choices[0].message.content}")
    except Exception as e:
        print(f"  Error: {e}")


async def main():
    if not API_KEY:
        print("OPENAI_API_KEY is not set. Put your key in .env first.")
        return 1

    print("=" * 60)
    print("MODEL LISTING TOOL")
    print("=" * 60)
    print(f"\nBase URL: {BASE_URL}")

    client = AsyncOpenAI(api_key=API_KEY, base_url=BASE_URL)
    try:
        await list_models(client)
    except Exception as e:
        print(f"\nError listing models: {e}")
        print("\nCheck that OPENAI_API_KEY (and OPENAI_BASE_URL, if set) are correct.")
        return 1

    test_model = os.getenv("TEST_MODEL")
    if test_model:
        await test_model_access(client, test_model)

    print("\n" + "=" * 60)
    print("Done!")
    print("=" * 60)
    print("\nTip: set TEST_MODEL=<model_name> to test one model specifically.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
