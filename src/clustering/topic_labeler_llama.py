import json
from pathlib import Path
from .llama_client import LlamaClient


VALID_CATEGORIES = {
    "news",
    "global politics",
    "economics",
    "sports",
    "events"
}

# Optional: fuzzy matching map for common LLM variations
CATEGORY_SYNONYMS = {
    "world": "news",
    "us-news": "news",
    "science": "news",
    "earth": "news",
    "health": "news",

    "politics": "global politics",
    "diplomacy": "global politics",
    "conflict": "global politics",
    "government": "global politics",

    "business": "economics",
    "finance": "economics",
    "economy": "economics",
    "market": "economics",
    "innovation": "economics",

    "tournament": "sports",
    "league": "sports",
    "match": "sports",

    "culture": "events",
    "arts": "events",
    "media": "events",
    "festival": "events",
    "accident": "events",
}


class LlamaTopicLabeler:
    def __init__(self):
        self.client = LlamaClient()
        prompt_path = Path(__file__).parent / "prompts" / "topic_prompt.txt"
        self.base_prompt = prompt_path.read_text()

    def build_prompt(self, text: str) -> str:
        return f"{self.base_prompt}\n\nArticle:\n{text}\n\nCategories:"

    async def label_topics(self, article_text: str) -> dict:
        prompt = self.build_prompt(article_text)

        # Request to LLaMA
        response = await self.client.generate(
            prompt=prompt,
            temperature=0.0,
            max_tokens=256
        )

        # Must be a string
        if not isinstance(response, str):
            print("Warning: LLM returned non-string:", type(response))
            return self._fallback()

        raw = response.strip()

        # Try direct JSON parsing
        parsed = self._try_parse_json(raw)
        if parsed:
            return self._normalize_output(parsed)

        # Try extracting JSON substring
        parsed = self._extract_json(raw)
        if parsed:
            return self._normalize_output(parsed)

        # Parsing failed
        print("Warning: Could not parse LLM output.\nRaw was:\n", raw)
        return self._fallback()

    # -----------------------------------------------------
    # JSON parsing helpers
    # -----------------------------------------------------

    def _try_parse_json(self, text: str):
        try:
            return json.loads(text)
        except Exception:
            return None

    def _extract_json(self, text: str):
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            snippet = text[start:end]

            # Fix trailing commas
            snippet = snippet.replace(",}", "}").replace(",]", "]")

            return json.loads(snippet)
        except Exception:
            return None

    # -----------------------------------------------------
    # Normalization logic
    # -----------------------------------------------------

    def _normalize_output(self, data: dict):
        """
        Force the LLM output into the correct schema and apply category mapping.
        """

        primary = data.get("primary_category", "")
        if isinstance(primary, str):
            primary = primary.strip().lower()

        # Map synonyms or incorrect labels
        if primary not in VALID_CATEGORIES:
            primary = CATEGORY_SYNONYMS.get(primary, primary)

        # Final guarantee: must be one of the big 5
        if primary not in VALID_CATEGORIES:
            primary = "news"   # safest default

        # Cleanup secondary tags
        secondary = data.get("secondary_tags") or []
        if isinstance(secondary, list):
            secondary = [tag.lower() for tag in secondary]

        # Confidence normalization
        conf = data.get("confidence", "0.9")
        try:
            conf = str(float(conf))
        except Exception:
            conf = "0.9"

        return {
            "primary_category": primary,
            "secondary_tags": secondary,
            "confidence": conf
        }

    # -----------------------------------------------------
    # Fallback if absolutely nothing else works
    # -----------------------------------------------------

    def _fallback(self):
        return {
            "primary_category": "news",   # safe default category
            "secondary_tags": [],
            "confidence": "0.0"
        }
