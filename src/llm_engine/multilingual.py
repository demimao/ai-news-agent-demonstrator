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

# Map ISO language codes to MarianMT model names.
# Extend this dict as needed when you add more languages.
_MARIAN_MODELS = {
    "de": "Helsinki-NLP/opus-mt-de-en",
    "fr": "Helsinki-NLP/opus-mt-fr-en",
    "es": "Helsinki-NLP/opus-mt-es-en",
    "it": "Helsinki-NLP/opus-mt-it-en",
    # Add more as needed, e.g.:
    # "ru": "Helsinki-NLP/opus-mt-ru-en",
    # "nl": "Helsinki-NLP/opus-mt-nl-en",
}

_model_cache: Dict[str, Tuple[MarianMTModel, MarianTokenizer]] = {}
_model_lock = Lock()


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
        _model_cache[model_name] = (model, tokenizer)
        return model, tokenizer


# ---------------------------------------------------------------------------
# Low-level translation helpers
# ---------------------------------------------------------------------------

def _chunk_text_for_translation(text: str, max_chars: int = 1500) -> List[str]:
    """
    Split a long text into roughly max_chars chunks, preserving punctuation.

    Strategy:
    - Normalize whitespace
    - Split by sentence boundaries using regex (., !, ?, and their Chinese equivalents)
    - Greedily pack sentences into chunks up to ~max_chars
    - Never strip the end punctuation from sentences
    """
    if not text:
        return []

    # Normalize whitespace
    text_norm = " ".join(text.split()).strip()
    if not text_norm:
        return []

    # Split into sentences by punctuation + following whitespace
    # Supports: . ! ? 。 ！ ？
    sentences = re.split(r'(?<=[\.!?。！？])\s+', text_norm)

    # Remove any accidental empty segments
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        return []

    chunks: List[str] = []
    current = ""

    for sent in sentences:
        # If current chunk is empty, start with this sentence
        if not current:
            current = sent
            continue

        # If adding this sentence stays under max_chars, append to current chunk
        if len(current) + 1 + len(sent) <= max_chars:
            current = current + " " + sent
        else:
            # Close current chunk and start a new one
            chunks.append(current)
            current = sent

    # Flush last chunk
    if current:
        chunks.append(current)

    return chunks



def translate_text_to_en(text: str, src_lang: str) -> str:
    """
    Translate a single text into English using MarianMT, if needed.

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

    chunks = _chunk_text_for_translation(text)
    if not chunks:
        return ""

    translated_chunks: List[str] = []

    for chunk in chunks:
        # Explicitly typed batch to keep the type checker happy
        batch: BatchEncoding = tokenizer(
            [chunk],
            return_tensors="pt",
            padding=True,
            truncation=True,
        )

        input_ids = batch["input_ids"]
        attention_mask = batch.get("attention_mask", None)

        with torch.no_grad():
            generated = model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
            )

        translated = tokenizer.batch_decode(
            generated,
            skip_special_tokens=True,
        )
        translated_chunks.extend(translated)

    return " ".join(part.strip() for part in translated_chunks if part.strip())


# ---------------------------------------------------------------------------
# Article-level translation 
# ---------------------------------------------------------------------------

def translate_single_article(article: Dict[str, Any]) -> Dict[str, Any]:
    """
    Translate a single article into English for downstream embedding/clustering.

    Logic:
      - Preserve original fields as:
            original_title
            original_body
            original_language
      - Overwrite new fields as:
            title  -> English
            body   -> English
            language -> "en"
      - Leave all other metadata untouched (id, source, url, timestamps, etc.)
    """
    lang_raw = article.get("language", "en")
    lang_norm = _normalize_lang_code(lang_raw)

    title_orig = article.get("title", "") or ""
    body_orig = article.get("body", "") or ""

    # Shallow copy to avoid mutating original dict
    out: Dict[str, Any] = dict(article)

    # Always preserve originals (even if already English)
    out["original_title"] = title_orig
    out["original_body"] = body_orig
    out["original_language"] = lang_raw

    # If already English, just normalize language field and return
    if lang_norm == "en":
        out["language"] = "en"
        return out

    # Non-English → translate title + body
    try:
        translated_title = translate_text_to_en(title_orig, src_lang=lang_norm) if title_orig else ""
        translated_body = translate_text_to_en(body_orig, src_lang=lang_norm) if body_orig else ""
    except Exception as exc:
        # Fail loudly but with context
        logger.error(
            f"[multilingual] Failed to translate article id={article.get('id')} "
            f"from lang='{lang_norm}': {exc}"
        )
        raise

    out["title"] = translated_title
    out["body"] = translated_body
    out["language"] = "en"

    return out


def translate_batch_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Batch translation of articles into English.

    Intended usage in the pipeline:

        articles = translate_articles_for_embedding(raw_articles)
        clusters = cluster_articles(articles, method="hdbscan", ...)
        clusters_for_summarization = attach_articles_to_clusters(clusters, articles)

    All returned articles will:
      - have 'language' == "en"
      - keep original_* fields for frontend / audit
    """
    translated: List[Dict[str, Any]] = []

    for art in articles:
        try:
            translated.append(translate_single_article(art))
        except ValueError as e:
            # Unsupported language or config issue → log and skip or re-raise.
            # Here we choose to SKIP the article to avoid breaking the whole batch.
            logger.warning(
                f"[multilingual] Skipping article id={art.get('id')} due to error: {e}"
            )
        except Exception as e:
            logger.error(
                f"[multilingual] Unexpected error while translating article "
                f"id={art.get('id')}: {e}"
            )
            raise

    return translated