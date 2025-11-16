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
    Removes scripts, styles, comments, and returns clean text.
    """
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    # Remove scripts and styles
    for element in soup(["script", "style"]):
        element.decompose()

    text = soup.get_text(separator=" ")

    # Further cleanup: remove unicode noise
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_spacing(text: str) -> str:
    """
    Normalize whitespace (spaces, tabs, line breaks).
    Ensures consistent spacing for downstream processing.
    """
    if not text:
        return ""

    # Replace multiple whitespaces with single space
    text = re.sub(r"\s+", " ", text)

    return text.strip()
