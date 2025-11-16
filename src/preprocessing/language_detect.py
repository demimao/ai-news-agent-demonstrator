from langdetect import detect, DetectorFactory

# Ensure deterministic results from langdetect
DetectorFactory.seed = 0

def detect_language(text: str) -> str:
    """
    Robust language detection for preprocessing.
    
    Rules:
    - If text is empty or very short → return 'en' (default)
    - Try to detect using langdetect
    - Only keep 'en' or 'de'
    - All other detected languages → fallback to 'en'
    - On any detection error → fallback to 'en'

    The dataset consists mainly of English articles, 
    so English is used as the default for stability.
    """

    # Very short texts cannot be detected reliably
    if not text or len(text.strip()) < 20:
        return "en"

    try:
        lang = detect(text)

        # Only allow English or German as valid outputs
        if lang in ["en", "de"]:
            return lang

        # Everything else defaults to English
        return "en"

    except Exception:
        # If detection fails → default to English
        return "en"
