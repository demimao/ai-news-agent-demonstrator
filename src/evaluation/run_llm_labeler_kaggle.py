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

from src.llm_engine import llama_client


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

        print(f"[Batch {b+1}/{n_batches}] {batch_correct}/{len(batch_df)} correct. Saved: {out_path}")

    accuracy = (total_correct / total_seen) * 100 if total_seen else 0.0
    print(f"\nOverall accuracy: {accuracy:.2f}% ({total_correct}/{total_seen})")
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