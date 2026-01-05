"""
LLaMA-based category evaluation on Kaggle/BBC dataset (no clustering).

Expected input (train):
- ArticleId, Text, Category

We sample N articles from train, run LLaMA to predict one of the fixed categories,
compare against ground truth, and store results as JSON in data/output.

Output per record:
{
  "article_id": "...",
  "true_category": "politics",
  "predicted_category": "politics",
  "correct": true
}
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Tuple, cast

import pandas as pd

from llm_engine import llama_client


# Kaggle/BBC categories (normalized to lowercase)
CATEGORIES = ["business", "entertainment", "politics", "sport", "tech"]


def _normalize_category(label: str) -> str:
    if label is None:
        return ""
    return label.strip().lower().replace('"', "").replace("'", "")


def _build_prompt(text: str) -> str:
    categories_str = "\n".join(f"- {c}" for c in CATEGORIES)
    return (
        "You are classifying a news article into exactly one category.\n"
        "Choose the SINGLE best category from the list below.\n"
        "Do NOT create new categories.\n"
        "Return ONLY the category name, exactly as written.\n\n"
        "CATEGORIES:\n"
        f"{categories_str}\n\n"
        "ARTICLE TEXT:\n"
        f"{text}\n\n"
        "CATEGORY:"
    )


def _llama_predict_category(text: str, max_tokens: int = 8) -> str:
    prompt = _build_prompt(text=text)

    raw = llama_client.generate_raw(
        prompt=prompt,
        max_tokens=max_tokens,
    )

    first_line = (raw or "").strip().split("\n")[0]
    pred = _normalize_category(first_line)

    # Enforce fixed category set
    for c in CATEGORIES:
        if pred == c:
            return c

    # Fallback: try to recover if model responded with extra words
    for c in CATEGORIES:
        if c in pred.split():
            return c 

    return ""


def _read_train_csv(train_path: str) -> pd.DataFrame:
    df = pd.read_csv(train_path)

    required = {"ArticleId", "Text", "Category"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Train CSV missing columns: {sorted(missing)}. "
            f"Found columns: {list(df.columns)}"
        )

    df = df.copy()
    df["ArticleId"] = df["ArticleId"].astype(str)
    df["Text"] = df["Text"].fillna("").astype(str)
    df["Category"] = df["Category"].fillna("").astype(str).map(_normalize_category)

    # Keep only rows with valid category
    df = df[df["Category"].isin(CATEGORIES)]
    return cast(pd.DataFrame, df)


def _sample_articles(df: pd.DataFrame, n_total: int, seed: int) -> pd.DataFrame:
    if n_total > len(df):
        n_total = len(df)

    sampled = df.sample(n=n_total, random_state=seed).reset_index(drop=True)
    return cast(pd.DataFrame, sampled)


def _ensure_output_dir(output_dir: str) -> None:
    os.makedirs(output_dir, exist_ok=True)


def _write_json(path: str, records: List[Dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)


@dataclass
class BatchResult:
    batch_index: int
    n: int
    correct: int


def run_evaluation(
    train_path: str,
    output_dir: str,
    n_total: int = 300,
    batch_size: int = 30,
    seed: int = 42,
    max_tokens: int = 8,
) -> Tuple[float, List[BatchResult]]:
    df_train = _read_train_csv(train_path=train_path)
    df_eval = _sample_articles(df_train, n_total=n_total, seed=seed)

    _ensure_output_dir(output_dir)

    n_batches = math.ceil(len(df_eval) / batch_size)
    batch_results: List[BatchResult] = []

    total_correct = 0
    total_seen = 0
    
    # Track per-category statistics
    category_stats: Dict[str, Dict[str, int]] = {
        cat: {"total": 0, "correct": 0, "incorrect": 0} 
        for cat in CATEGORIES
    }

    for b in range(n_batches):
        start = b * batch_size
        end = min((b + 1) * batch_size, len(df_eval))
        batch_df = df_eval.iloc[start:end]

        records: List[Dict] = []
        batch_correct = 0

        for _, row in batch_df.iterrows():
            article_id = str(row["ArticleId"])
            text = str(row["Text"])
            true_cat = _normalize_category(str(row["Category"]))

            pred_cat = _llama_predict_category(text=text, max_tokens=max_tokens)
            correct = (pred_cat == true_cat)

            if correct:
                batch_correct += 1
                if true_cat in category_stats:
                    category_stats[true_cat]["correct"] += 1
            else:
                if true_cat in category_stats:
                    category_stats[true_cat]["incorrect"] += 1
            
            if true_cat in category_stats:
                category_stats[true_cat]["total"] += 1

            records.append(
                {
                    "article_id": article_id,
                    "true_category": true_cat,
                    "predicted_category": pred_cat,
                    "correct": bool(correct),
                }
            )

        out_name = "test_kaggle_results.json" if n_batches == 1 else f"test_kaggle_results_{b+1}.json"
        out_path = os.path.join(output_dir, out_name)
        _write_json(out_path, records)

        total_correct += batch_correct
        total_seen += len(batch_df)

        batch_results.append(BatchResult(batch_index=b + 1, n=len(batch_df), correct=batch_correct))

        batch_accuracy = (batch_correct / len(batch_df)) * 100 if len(batch_df) > 0 else 0.0
        print(f"[Batch {b+1}/{n_batches}] {batch_correct}/{len(batch_df)} correct ({batch_accuracy:.1f}%) | Saved: {out_path}")

    # Calculate overall accuracy
    accuracy = (total_correct / total_seen) * 100 if total_seen else 0.0
    
    # Print presentation-ready results
    print("\n" + "=" * 80)
    print(" " * 25 + "EVALUATION RESULTS SUMMARY")
    print("=" * 80)
    print()
    
    print("📊 OVERALL PERFORMANCE")
    print("-" * 80)
    print(f"  Total Articles Evaluated:    {total_seen:>6}")
    print(f"  Correct Predictions:         {total_correct:>6}")
    print(f"  Incorrect Predictions:       {total_seen - total_correct:>6}")
    print(f"  Overall Accuracy:            {accuracy:>6.2f}%")
    print()
    
    print("📈 PER-CATEGORY ACCURACY BREAKDOWN")
    print("-" * 80)
    print(f"  {'Category':<20} {'Total':>8} {'Correct':>8} {'Accuracy':>12}")
    print("  " + "-" * 48)
    
    for cat in CATEGORIES:
        stats = category_stats[cat]
        cat_total = stats["total"]
        cat_correct = stats["correct"]
        cat_accuracy = (cat_correct / cat_total * 100) if cat_total > 0 else 0.0
        cat_name = cat.capitalize()
        print(f"  {cat_name:<20} {cat_total:>8} {cat_correct:>8} {cat_accuracy:>11.2f}%")
    
    print()
    print("📋 EVALUATION CONFIGURATION")
    print("-" * 80)
    print(f"  Dataset:                     Kaggle/BBC News")
    print(f"  Model:                       LLaMA 3.2 (via Ollama)")
    print(f"  Total Articles:              {n_total}")
    print(f"  Batch Size:                  {batch_size}")
    print(f"  Number of Batches:           {n_batches}")
    print(f"  Categories Evaluated:        {', '.join([c.capitalize() for c in CATEGORIES])}")
    print()
    
    print("=" * 80)
    print()
    
    return accuracy, batch_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate LLaMA category labelling on Kaggle/BBC train set.")
    parser.add_argument("--train_path", type=str, required=True, help="Path to train CSV with ArticleId,Text,Category")
    parser.add_argument("--output_dir", type=str, default="data/output", help="Where to write JSON results")
    parser.add_argument("--n_total", type=int, default=300, help="Total number of articles to evaluate (sampled from train)")
    parser.add_argument("--batch_size", type=int, default=30, help="Batch size (e.g., 30)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for sampling")
    parser.add_argument("--max_tokens", type=int, default=8, help="Max tokens for category output")
    args = parser.parse_args()

    run_evaluation(
        train_path=args.train_path,
        output_dir=args.output_dir,
        n_total=args.n_total,
        batch_size=args.batch_size,
        seed=args.seed,
        max_tokens=args.max_tokens,
    )


if __name__ == "__main__":
    main()
