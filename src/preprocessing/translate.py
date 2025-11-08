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