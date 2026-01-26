"""
metrics.py
==========

This module defines placeholder interfaces for evaluation metrics used in
the summarization pipeline. It currently provides skeleton functions for:

    - compute_rouge()
    - compute_bertscore()
    - compute_bleu()

"""

from typing import List, Dict, Any


def compute_rouge(references: List[str], summaries: List[str]) -> Dict[str, Any]:
    """
    Compute ROUGE scores between reference texts and system-generated summaries.

    Parameters
    ----------
    references : List[str]
        List of reference (gold) summaries or original texts.
    summaries : List[str]
        List of system-generated summaries.

    Returns
    -------
    Dict[str, Any]
        Placeholder dictionary for ROUGE scores.
        Example target structure (for later implementation):
            {
                "rouge-1": {"precision": ..., "recall": ..., "f1": ...},
                "rouge-2": {...},
                "rouge-l": {...},
            }
    """
    # TODO: Implement ROUGE computation using `rouge_score` in a later task.
    return {
        "rouge-1": {},
        "rouge-2": {},
        "rouge-l": {},
    }


def compute_bertscore(references: List[str], summaries: List[str]) -> Dict[str, Any]:
    """
    Compute BERTScore between reference texts and system-generated summaries.

    Parameters
    ----------
    references : List[str]
        List of reference (gold) summaries or original texts.
    summaries : List[str]
        List of system-generated summaries.

    Returns
    -------
    Dict[str, Any]
        Placeholder dictionary for BERTScore results.
        Example target structure (for later implementation):
            {
                "precision": float,
                "recall": float,
                "f1": float,
                "per_sample": {
                    "precision": List[float],
                    "recall": List[float],
                    "f1": List[float],
                },
            }
    """
    # TODO: Implement BERTScore computation using `bert_score` in a later task.
    return {
        "precision": None,
        "recall": None,
        "f1": None,
        "per_sample": {
            "precision": [],
            "recall": [],
            "f1": [],
        },
    }


def compute_bleu(references: List[str], summaries: List[str]) -> Dict[str, Any]:
    """
    Compute BLEU score between reference texts and system-generated summaries.

    Parameters
    ----------
    references : List[str]
        List of reference (gold) summaries or original texts.
    summaries : List[str]
        List of system-generated summaries.

    Returns
    -------
    Dict[str, Any]
        Placeholder dictionary for BLEU scores.
        Example target structure (for later implementation):
            {
                "bleu": float,
                "per_sample": List[float],
            }
    """
    # TODO: Implement BLEU computation using `sacrebleu` or similar in a later task.
    return {
        "bleu": None,
        "per_sample": [],
    }
