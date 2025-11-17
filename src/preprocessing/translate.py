"""
translator.py
=============
Handles bidirectional language translation between English and German
to support multilingual summarization.

This module uses MarianMT transformer models (Hugging Face) to translate:
- German → English, for running English-only summarization models
- English → German, for generating localized summaries for German output

The translation logic ensures language consistency across preprocessing and
postprocessing stages of the LLM Processing Pipeline.
"""

from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0  # makes detection stable


def translate_text(text: str, target_language: str = "en") -> str:
    """
    Translates text into the requested target language.
    
    This is a placeholder version until a real model such as MarianMT
    is integrated. It provides basic support for German to English and
    English to German translation.
    
    Steps:
    1. Validate input.
    2. Detect the input language.
    3. If the input is already in the target language, return it unchanged.
    4. Apply a simple mock translation based on a mapping.
    5. Handle unknown language pairs gracefully.
    
    Parameters
    ----------
    text : str
        Input text for translation.
    target_language : str
        Language code such as "en" or "de".
    
    Returns
    -------
    str
        Placeholder translated output.
    """

    # Validate input
    if not isinstance(text, str) or len(text.strip()) == 0:
        return ""

    # Attempt to detect the input language
    try:
        detected_language = detect(text)
    except Exception:
        detected_language = target_language

    # If already in the target language, return unchanged
    if detected_language == target_language:
        return text

    # Simple mock translations
    mock_translation_map = {
        ("de", "en"): lambda t: f"[translated to English] {t}",
        ("en", "de"): lambda t: f"[übersetzt ins Deutsche] {t}",
    }

    key = (detected_language, target_language)

    if key in mock_translation_map:
        return mock_translation_map[key](text)

    # Fallback for all other language pairs
    return text

