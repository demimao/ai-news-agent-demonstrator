"""
summarizer.py
========
This module implements the LLM-based summarization component using a
pre-trained BART model from Hugging Face. It provides a single function,
`summarize_text()`, which generates summaries for cleaned article text and
supports configurable parameters such as `min_length`, `max_length`, and
`do_sample`. The model is loaded lazily for efficiency. This module serves as
the core summarization logic and integrates with the pipeline and API.
"""

from typing import Union, List, Dict, Any, Optional
from transformers import pipeline
import json
from pathlib import Path


# Global pipeline instance so we only load the model once
_summarization_pipeline = None


def _get_summarization_pipeline(
    model_name: str = "facebook/bart-large-cnn",
    # device: -1=CPU, 0=GPU
    device: int = -1,
):
    """
    Lazily initialize and return the Hugging Face summarization pipeline.

    Parameters
    ----------
    model_name : str
        HF model ID to use for summarization.
    device : int
        -1 for CPU, 0 for first GPU, etc.
    """
    global _summarization_pipeline

    # Only load the pipeline if it has not been created already
    if _summarization_pipeline is None:
        _summarization_pipeline = pipeline(
            task="summarization",
            model=model_name,
            tokenizer=model_name,
            device=device,
        )
    return _summarization_pipeline


def summarize_text(
    text: Union[str, List[str]],
    min_length: int = 30,
    max_length: int = 120,
    do_sample: bool = False,
    model_name: str = "facebook/bart-large-cnn",
    device: int = -1,
    **generate_kwargs: Any,
) -> Union[str, List[str]]:
    """
    Summarize a single cleaned article text or a list of texts.

    Parameters
    ----------
    text : str | List[str]
        Input text(s), assumed to be pre-cleaned by the preprocessing module.
    min_length : int
        Minimum length of the generated summary (in tokens).
    max_length : int
        Maximum length of the generated summary (in tokens).
    do_sample : bool
        If True, use sampling (more diverse summaries).
        If False, use deterministic decoding (greedy/beam).
    model_name : str
        Hugging Face model identifier for summarization.
    device : int
        -1 for CPU, 0 for first GPU, etc.
    **generate_kwargs :
        Additional generation parameters (num_beams, temperature, top_p, etc).

    Returns
    -------
    str | List[str]
        Summary (for single string input) or list of summaries.
    """
    # Handle trivial empty input
    if isinstance(text, str):
        if not text.strip():
            return ""
    else:
        if not text:
            return [] 

    # Load BART summarization model
    pipe = _get_summarization_pipeline(model_name=model_name, device=device)

    params: Dict[str, Any] = {
        "min_length": min_length,
        "max_length": max_length,
        "do_sample": do_sample,
    }
    params.update(generate_kwargs)

    # HF pipeline supports both str and List[str]
    result = pipe(text, **params)

    # Result is always a list of dicts: [{"summary_text": "..."}]
    # Ensure same structure as input (string in → string out; list in → list out)
    if isinstance(text, str):
        return result[0]["summary_text"]
    else:
        return [r["summary_text"] for r in result]
    
# Chunk function
"""
This splits long text into overlapping chunks of at most 'max_words' words.
Overlap helps to keep some context between chunks
"""
def chunk_text(
    text: str,
    max_words: int = 400,
    overlap_words: int = 50 
) -> List[str]:  
    words = text.split()
    n = len(words)
    if n <= max_words:
        return [" ".join(words)]

    chunks = []
    start = 0

    while start < n:
        end = min(start + max_words, n)
        chunk_words = words[start:end]
        chunks.append(" ".join(chunk_words))

        if end == n:
            break

        # move start forward but keep an overlap
        start = end - overlap_words

    return chunks 

# hierarchical summary
"""
Hierarchical summarization for long texts:
1. Chunk the text into ~max_words word chunks.
2. Summarize each chunk individually.
3. If there is more than one chunk, summarize the concatenation
of all partial summaries again to get a final mega-summary.
"""    
def hierarchical_summarize(
    text: str,
    max_words: int = 400,
    overlap_words: int = 50
) -> str:
    
    # Chunk long text
    chunks = chunk_text(text, max_words=max_words, overlap_words=overlap_words)
    print(f"Number of chunks: {len(chunks)}")

    # Summarize each chunk
    partial_summaries = []
    for chunk in chunks:
        partial = summarize_text(chunk)
        partial_summaries.append(partial)

    # If we have only one chunk, we’re done
    if len(partial_summaries) == 1:
        return partial_summaries[0]
    
    # If more, summarize the summaries
    combined = " ".join(partial_summaries)
    final_summary = summarize_text(combined)
    return final_summary      

def summarize_summaries(
    summaries: list[str],
    # The length of the mega-summary
    min_length: int = 50,
    max_length: int = 500,
    **kwargs
) -> str:
    """
    Take a list of per-article summaries and collapse them into
    one mega-summary using the BART-based summarize_text().
    """
    if not summaries:
        return ""

    # Combine all summaries into one text
    combined = " ".join(summaries)

    # Use your existing BART wrapper
    mega_summary = summarize_text(
        combined,
        min_length=min_length,
        max_length=max_length,
        **kwargs
    )

    return mega_summary
