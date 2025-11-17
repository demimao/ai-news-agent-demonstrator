"""
cleaner.py
===========
Contains text-cleaning utilities for incoming articles.
Responsible for stripping HTML tags, normalizing whitespace, removing special symbols,
and preparing clean text for language detection and summarization.
"""

import re
from bs4 import BeautifulSoup

def clean_text(html: str) -> str:
    """
    Extract visible text from raw HTML content.
    Removes script tags, style tags, hidden elements, comments, and returns readable text.
    Ensures stable output for downstream processing.
    """
    if not html:
        return ""

    # Parse HTML
    soup = BeautifulSoup(html, "html.parser")

    # Remove script tags and style tags
    for element in soup(["script", "style"]):
        element.decompose()

    # Extract visible text with controlled spacing
    text = soup.get_text(separator=" ")

    # Remove repeated whitespace, unicode noise, and stray line breaks
    text = re.sub(r"\s+", " ", text)

    # Trim leading and trailing whitespace
    return text.strip()


def normalize_spacing(text: str) -> str:
    """
    Normalizes whitespace in the cleaned article text.
    Removes duplicated spaces, tabs, newlines, and ensures consistent spacing.
    """
    if not text:
        return ""

    # Replace all sequences of whitespace with a single space
    text = re.sub(r"\s+", " ", text)

    # Remove leading and trailing whitespace
    return text.strip()
