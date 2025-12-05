import aiohttp
import json
import asyncio

class LlamaClient:
    def __init__(self, host="http://localhost:11434"):
        self.host = host

    async def generate(self, prompt: str, temperature: float = 0.0, max_tokens: int = 256):
        url = f"{self.host}/api/generate"

        payload = {
            "model": "llama3",
            "prompt": prompt,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False
        }

        timeout = aiohttp.ClientTimeout(total=600)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload) as resp:
                data = await resp.json()

        # Return ONLY the LLM text response, not the full debug structure
        if isinstance(data, dict) and "response" in data:
            return data["response"]

        return ""
