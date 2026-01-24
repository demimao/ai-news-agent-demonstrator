# src/llm_engine/multilingual.py

from __future__ import annotations

from typing import Any, Dict, List, Tuple
from threading import Lock

import logging
import torch
import re

from transformers import MarianMTModel, MarianTokenizer
from transformers.tokenization_utils_base import BatchEncoding

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MarianMT model registry & lazy loading
# ---------------------------------------------------------------------------

# Map ISO language codes to MarianMT model names (source -> English).
# Extend this dict as needed when you add more languages.
_MARIAN_MODELS: Dict[str, str] = {
    "de": "Helsinki-NLP/opus-mt-de-en",
    "fr": "Helsinki-NLP/opus-mt-fr-en",
    "es": "Helsinki-NLP/opus-mt-es-en",
    "it": "Helsinki-NLP/opus-mt-it-en",
}

# Cache: model_name -> (model, tokenizer)
_model_cache: Dict[str, Tuple[MarianMTModel, MarianTokenizer]] = {}
_model_lock = Lock()

# MarianMT typical max input length is 512 tokens (confirmed in your environment).
_MAX_INPUT_TOKENS = 512


def _get_device() -> torch.device:
    """Select compute device. Prefers GPU if available."""
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def _normalize_lang_code(lang: str | None) -> str:
    """
    Normalize language code to a short ISO-like key used in _MARIAN_MODELS.
    Examples:
        "de", "de-DE" -> "de"
        None -> "en" (default)
    """
    if not lang:
        return "en"

    lang = lang.strip().lower()
    if not lang:
        return "en"

    # handle codes like "de-DE"
    if "-" in lang:
        lang = lang.split("-", 1)[0]

    return lang


def _get_marian_model_for_lang(lang: str) -> Tuple[MarianMTModel, MarianTokenizer]:
    """
    Lazily load and cache the MarianMT model for a given source language.
    If lang == "en", this function should not be called (we skip translation).
    """
    lang = _normalize_lang_code(lang)

    if lang not in _MARIAN_MODELS:
        raise ValueError(
            f"[multilingual] No MarianMT model configured for language '{lang}'. "
            f"Add a mapping to _MARIAN_MODELS or handle this language upstream."
        )

    model_name = _MARIAN_MODELS[lang]

    # Double-checked locking to avoid race conditions in multi-thread setups
    if model_name in _model_cache:
        return _model_cache[model_name]

    with _model_lock:
        if model_name in _model_cache:
            return _model_cache[model_name]

        logger.info(f"[multilingual] Loading MarianMT model: {model_name}")
        tokenizer = MarianTokenizer.from_pretrained(model_name)
        model = MarianMTModel.from_pretrained(model_name)

        device = _get_device()
        model.to(device)
        model.eval()

        _model_cache[model_name] = (model, tokenizer)
        return model, tokenizer


# ---------------------------------------------------------------------------
# Low-level translation helpers
# ---------------------------------------------------------------------------

def _chunk_text_for_translation(text: str, max_chars: int = 1200) -> List[str]:
    """
    Split a long text into roughly max_chars chunks, preserving punctuation.
    """
    if not text:
        return []

    # Normalize whitespace
    text_norm = " ".join(text.split()).strip()
    if not text_norm:
        return []

    # Split into sentences by punctuation + following whitespace
    sentences = re.split(r"(?<=[\.!?。！？])\s+", text_norm)

    # Remove any accidental empty segments
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return []

    chunks: List[str] = []
    current = ""

    for sent in sentences:
        if not current:
            current = sent
            continue

        if len(current) + 1 + len(sent) <= max_chars:
            current = current + " " + sent
        else:
            chunks.append(current)
            current = sent

    if current:
        chunks.append(current)

    return chunks


def translate_text_to_en(text: str, src_lang: str) -> str:
    """
    Translate a text into English using MarianMT, if needed.

    - If src_lang is English, returns the text unchanged.
    - If src_lang is not supported in _MARIAN_MODELS, raises ValueError.
    """
    src_lang_norm = _normalize_lang_code(src_lang)

    # Already English – no-op
    if src_lang_norm == "en":
        return text

    text = text or ""
    if not text.strip():
        return text

    model, tokenizer = _get_marian_model_for_lang(src_lang_norm)
    device = next(model.parameters()).device

    chunks = _chunk_text_for_translation(text)
    if not chunks:
        return ""

    # Batch translate chunks in one go
    batch: BatchEncoding = tokenizer(
        chunks,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=_MAX_INPUT_TOKENS,
    )

    input_ids = batch["input_ids"].to(device)
    attention_mask = batch.get("attention_mask")
    if attention_mask is not None:
        attention_mask = attention_mask.to(device)

    with torch.no_grad():
        generated = model.generate(
            input_ids=input_ids,
            attention_mask=attention_mask,
            num_beams=4,
            early_stopping=True,
        )

    translated_chunks = tokenizer.batch_decode(generated, skip_special_tokens=True)
    return " ".join(part.strip() for part in translated_chunks if part and part.strip())


# ---------------------------------------------------------------------------
# Article-level translation
# ---------------------------------------------------------------------------

def translate_single_article(article: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translate a single article into English for downstream embedding/clustering.

    Output contract (per your decision):
      - Always set:
            original_language  (normalized: "en", "de", ...)
      - Always end with:
            language == "en"
      - Do NOT store original_title/original_body (keeps payload light)
      - Translate title/body ONLY if language != "en"
    """
    lang_raw = article.get("language", "en")
    lang_norm = _normalize_lang_code(lang_raw)

    title = article.get("title", "") or ""
    body = article.get("body", "") or ""

    out: Dict[str, Any] = dict(article)

    # Always add the minimal provenance field
    out["original_language"] = lang_norm

    # English: no translation; just normalize language
    if lang_norm == "en":
        out["language"] = "en"
        return out

    # Non-English -> translate title/body into English
    try:
        out["title"] = translate_text_to_en(title, src_lang=lang_norm) if title else ""
        out["body"] = translate_text_to_en(body, src_lang=lang_norm) if body else ""
        out["language"] = "en"
        return out
    except Exception as exc:
        logger.error(
            f"[multilingual] Failed to translate article id={article.get('id')} "
            f"from lang='{lang_norm}': {exc}"
        )
        raise


def translate_batch_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Batch translation of articles into English.

    Error policy:
      - If language is unsupported (ValueError), keep the article but mark translation_failed=True.
        Also attach original_language (normalized) for debugging/audit.
      - Unexpected exceptions: raise.
    """
    translated: List[Dict[str, Any]] = []

    for art in articles:
        try:
            translated.append(translate_single_article(art))
        except ValueError as e:
            logger.warning(
                f"[multilingual] Translation unsupported for article id={art.get('id')}: {e}"
            )
            art2 = dict(art)
            art2["translation_failed"] = True
            art2["original_language"] = _normalize_lang_code(art.get("language", "en"))
            translated.append(art2)
        except Exception as e:
            logger.error(
                f"[multilingual] Unexpected error while translating article "
                f"id={art.get('id')}: {e}"
            )
            raise

    return translated


# ---------------------------------------------------------------------------
# Debug / introspection helper (optional)
# ---------------------------------------------------------------------------

def get_translation_model_limits(src_lang: str) -> Dict[str, Any]:
    """
    Utility to introspect tokenizer/model limits for a given source language model.
    Useful for debugging in dev. Not used by the pipeline.

    Returns:
        dict with tokenizer.model_max_length, config.max_position_embeddings, config.max_length
    """
    src_lang_norm = _normalize_lang_code(src_lang)
    if src_lang_norm == "en":
        return {"note": "English text does not require translation in this module."}

    model, tokenizer = _get_marian_model_for_lang(src_lang_norm)
    return {
        "tokenizer.model_max_length": getattr(tokenizer, "model_max_length", None),
        "config.max_position_embeddings": getattr(model.config, "max_position_embeddings", None),
        "config.max_length": getattr(model.config, "max_length", None),
        "device": str(next(model.parameters()).device),
        "model_name": _MARIAN_MODELS.get(src_lang_norm),
    }
