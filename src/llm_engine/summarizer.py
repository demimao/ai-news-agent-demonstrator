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


if __name__ == "__main__":
    # Simple manual test with mock "cleaned" text
    sample_text = (
        "The government of Lesotho has announced a new initiative to improve digital infrastructure "
        "across rural areas. The multi-year project aims to provide reliable internet access to "
        "underserved communities, supporting education, healthcare and local businesses. Officials "
        "expect that better connectivity will boost economic development and access to online services."
    )

    print("=== ORIGINAL TEXT ===")
    print(sample_text)

    summary = summarize_text(
        sample_text,
        min_length=20,
        max_length=60,
        do_sample=False,
    )

    print("\n=== GENERATED SUMMARY ===")
    print(summary)