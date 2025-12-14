"""
tone_rewriter_llama.py
======================

Post-processing module for rewriting summaries using three explicit and
independently selectable dimensions:

1. Editorial Tone
2. Writing Style
3. Output Format

Each rewrite request specifies exactly one value per dimension.
All dimensions are freely combinable.

The rewriting is purely stylistic.
No new facts may be added and the meaning must remain unchanged.
"""

from __future__ import annotations
from typing import Optional

from . import llama_client


# -----------------------------------------------------------------------
# Editorial tone definitions
# -----------------------------------------------------------------------

EDITORIAL_TONES = {
    "neutral": "objective, balanced, factual framing",
    "liberal": "slightly progressive editorial framing while keeping facts unchanged",
    "conservative": "slightly traditional editorial framing while keeping facts unchanged",
    "conversational": "friendly, approachable editorial framing while keeping facts unchanged",
}


# -----------------------------------------------------------------------
# Writing style definitions
# -----------------------------------------------------------------------

WRITING_STYLES = {
    "journalistic": "journalistic style, clear and factual, inverted pyramid",
    "academic": "academic style, careful wording, hedged claims",
    "executive": "executive briefing style, high-level and decision-focused",
    "linkedin": "LinkedIn-style writing, professional, engaging, and concise",
}


# -----------------------------------------------------------------------
# Output format definitions
# -----------------------------------------------------------------------

OUTPUT_FORMATS = {
    "paragraph": (
        "a single coherent paragraph with no headings, no bullet points, "
        "and no line breaks"
    ),
    "bullet_points": (
        "a list of bullet points using '-' as the bullet symbol, "
        "one sentence per bullet, no sub-bullets, no blank lines, "
        "no paragraphs"
    ),
    "tldr": (
        "first a short TL;DR section as its own paragraph starting with "
        "'TL;DR' on a separate line, followed by a blank line, "
        "then a normal paragraph with the full rewritten summary"
    ),
    "sections": (
        "short sections with clear headers, each followed by a short paragraph"
    ),
}

# -----------------------------------------------------------------------
# Prompt template
# -----------------------------------------------------------------------

REWRITE_PROMPT_TEMPLATE = """
Rewrite the following news summary according to the specified editorial tone,
writing style, and output format.

This is a journalism editing task, not political advocacy.

Strict rules:
- Keep all factual information accurate.
- Do NOT add new facts.
- Do NOT remove essential details.
- Do NOT change the meaning of the text.
- Preserve named entities.
- The changes must be stylistic and structural only.
- Output ONLY the rewritten text with no preamble.

Editorial tone:
{editorial_tone}

Writing style:
{writing_style}

Output format:
{output_format}

Text to rewrite:
\"\"\"{text}\"\"\"
"""


# -----------------------------------------------------------------------
# Main rewrite function
# -----------------------------------------------------------------------

def rewrite_summary(
    text: str,
    editorial_tone: str = "neutral",
    writing_style: str = "journalistic",
    output_format: str = "paragraph",
    language: str = "en",
    max_tokens: Optional[int] = None,
) -> str:
    """
    Rewrite a summary using three independent and freely combinable dimensions.

    Parameters
    ----------
    text : str
        The summary text to rewrite.
    editorial_tone : str
        One of: neutral, liberal, conservative, conversational.
    writing_style : str
        One of: journalistic, academic, executive, linkedin.
    output_format : str
        One of: paragraph, bullet_points, tldr, sections.
    language : str
        Output language, currently "en" only.
    max_tokens : Optional[int]
        Optional token limit override.

    Returns
    -------
    str
        The rewritten summary.
    """

    if not text.strip():
        return ""

    tone_desc = EDITORIAL_TONES.get(
        editorial_tone,
        EDITORIAL_TONES["neutral"],
    )

    style_desc = WRITING_STYLES.get(
        writing_style,
        WRITING_STYLES["journalistic"],
    )

    format_desc = OUTPUT_FORMATS.get(
        output_format,
        OUTPUT_FORMATS["paragraph"],
    )

    prompt = REWRITE_PROMPT_TEMPLATE.format(
        editorial_tone=tone_desc,
        writing_style=style_desc,
        output_format=format_desc,
        text=text.strip(),
    )

    rewritten = llama_client.generate_raw(
        prompt=prompt,
        max_tokens=max_tokens,
    )

    return rewritten.strip()
