"""
tone_rewriter_llama.py
======================

Post-processing module for rewriting summaries into different editorial tones
(neutral, conversational, concise, formal, liberal, conservative).

This module uses the same deterministic LLaMA backend and generation settings
as the summarizer_llama module, but applies a different prompt template.

The rewriting is purely stylistic—no new facts should be added, and the
meaning of the summary must remain unchanged.
"""

from __future__ import annotations
from typing import Optional

from . import llama_client


# -----------------------------------------------------------------------
# Tone style definitions
# -----------------------------------------------------------------------

TONE_STYLES = {
    "neutral": "objective, balanced, factual tone",
    "formal": "professional, structured, academic tone",
    "conversational": "casual, friendly, easy-to-read tone",
    "concise": "highly compressed, succinct tone with minimal adjectives",
    "liberal": "slightly progressive editorial tone while keeping facts unchanged",
    "conservative": "slightly traditional editorial tone while keeping facts unchanged",
}


# -----------------------------------------------------------------------
# Prompt template — SAFE, explicit, avoids model refusals
# -----------------------------------------------------------------------

TONE_PROMPT_TEMPLATE = """
Rewrite the following news summary into a {tone_description}.
This is a journalism editing task, not political advocacy.

Strict rules:
- Keep all factual information accurate.
- Do NOT add new facts.
- Do NOT remove essential details.
- Do NOT change the meaning of the text.
- Maintain objectivity and reliability.
- The tone shift must be stylistic only.
- Output ONLY the rewritten summary with no preamble.

Text to rewrite:
\"\"\"{text}\"\"\"
"""


# -----------------------------------------------------------------------
# Main rewrite function
# -----------------------------------------------------------------------

def rewrite_tone(
    text: str,
    tone: str = "neutral",
    language: str = "en",
    max_tokens: Optional[int] = None,
) -> str:
    """
    Rewrite a summary into a different stylistic tone using LLaMA.

    Parameters
    ----------
    text : str
        The summary text to rewrite.
    tone : str
        One of: neutral, conversational, concise, formal, liberal, conservative.
    language : str
        Output language (currently "en" only, but kept for compatibility).
    max_tokens : Optional[int]
        If provided, overrides model limits. If None, rely on preset.

    Returns
    -------
    str
        The rewritten summary text.
    """

    if not text.strip():
        return ""

    tone_description = TONE_STYLES.get(tone, "objective and balanced tone")

    prompt = TONE_PROMPT_TEMPLATE.format(
        tone_description=tone_description,
        text=text.strip(),
    )

    # Send request to LLaMA via ollama client
    rewritten = llama_client.generate_raw(
        prompt=prompt,
        max_tokens=max_tokens,
    )

    return rewritten.strip()
