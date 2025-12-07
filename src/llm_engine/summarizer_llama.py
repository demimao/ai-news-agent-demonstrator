import asyncio
from .llama_client import LlamaClient


class LlamaSummarizer:
    """
    Simple wrapper for generating summaries with the local LLaMA model.
    """

    def __init__(self):
        self.client = LlamaClient()

    async def summarize(self, text: str) -> str:
        """
        Sends a summarization request to the LLaMA client.
        """

        prompt = f"""
You are a news summarizer. Summarize the following text into 2–3 sentences,
capturing the key facts and main message. Avoid speculation.

Text:
{text}

Summary:
""".strip()

        response = await self.client.generate(
            prompt=prompt,
            temperature=0.0,
            max_tokens=200
        )

        # Ensure clean output
        if not isinstance(response, str):
            return "Summary unavailable."

        return response.strip()

