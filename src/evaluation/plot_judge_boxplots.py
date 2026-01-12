#!/usr/bin/env python3
"""
Generate per-metric box plots (one box per judge) from an LLM-as-a-Judge CSV.

Expected CSV columns (exact names):
  Metric,Judge,Score

Expected values (exact spelling/case):
  Metric ∈ {"Coherence","Consistency","Relevance","Fluency"}
  Judge  ∈ {"Qwen","Mistral-ai","Deepseek-ai"}
  Score  ∈ {1,2,3,4,5}   (integers)

Example row:
  Coherence,Qwen,4
"""

from __future__ import annotations

import os
import sys
import argparse
import pandas as pd
import matplotlib.pyplot as plt


METRICS = ["Coherence", "Consistency", "Relevance", "Fluency"]
JUDGES = ["Qwen", "Mistral-ai", "Deepseek-ai"]


def validate_df(df: pd.DataFrame) -> pd.DataFrame:
    required_cols = ["Metric", "Judge", "Score"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSV is missing required columns: {missing}\n"
            f"Found columns: {list(df.columns)}\n"
            f"Expected exactly: {required_cols}"
        )

    # Validate Metric values
    bad_metrics = df.loc[~df["Metric"].isin(METRICS), "Metric"].unique().tolist()
    if bad_metrics:
        raise ValueError(
            f"Invalid Metric values found: {bad_metrics}\n"
            f"Allowed Metric values: {METRICS}"
        )

    # Validate Judge values
    bad_judges = df.loc[~df["Judge"].isin(JUDGES), "Judge"].unique().tolist()
    if bad_judges:
        raise ValueError(
            f"Invalid Judge values found: {bad_judges}\n"
            f"Allowed Judge values: {JUDGES}"
        )

    # Validate Score values
    df["Score"] = pd.to_numeric(df["Score"], errors="coerce")
    if df["Score"].isna().sum() > 0:
        bad_rows = df.loc[df["Score"].isna(), ["Metric", "Judge", "Score"]].head(10)
        raise ValueError(
            "Some Score values could not be converted to numbers.\n"
            f"Bad rows (up to 10):\n{bad_rows}"
        )

    non_int = df.loc[df["Score"] % 1 != 0, ["Metric", "Judge", "Score"]]
    if not non_int.empty:
        raise ValueError(
            "Some Score values are not integers (expected 1–5 integers).\n"
            f"Bad rows (up to 10):\n{non_int.head(10)}"
        )

    df["Score"] = df["Score"].astype(int)

    out_of_range = df.loc[~df["Score"].between(1, 5), ["Metric", "Judge", "Score"]]
    if not out_of_range.empty:
        raise ValueError(
            "Some Score values are outside the allowed 1–5 range.\n"
            f"Bad rows (up to 10):\n{out_of_range.head(10)}"
        )

    return df


def plot_boxplots(df: pd.DataFrame, out_dir: str | None, show: bool) -> None:
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    for metric in METRICS:
        subset = df[df["Metric"] == metric]

        # One list of scores per judge (fixed order)
        data = [subset[subset["Judge"] == j]["Score"].tolist() for j in JUDGES]

        plt.figure(figsize=(7, 4.5))
        plt.boxplot(data, showfliers=True)
        plt.xticks(range(1, len(JUDGES) + 1), JUDGES)
        plt.ylim(1, 5)
        plt.ylabel("Score (1–5)")
        plt.title(f"Judge Score Distribution – {metric}")
        plt.grid(axis="y", linestyle="--", alpha=0.3)

        if out_dir:
            out_path = os.path.join(out_dir, f"boxplot_{metric}.png")
            plt.tight_layout()
            plt.savefig(out_path, dpi=200)
            print(f"Saved: {out_path}")

        if show:
            plt.show()

        plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate per-metric judge box plots from a CSV.")
    parser.add_argument(
        "--csv",
        default="data/input/judge_scores/all_judges_scores.csv",
        help="Path to CSV with columns: Metric,Judge,Score (default: data/input/judge_scores/all_judges_scores.csv)"
    )
    parser.add_argument(
        "--out",
        default="plots",
        help="Output directory for PNGs (default: plots). Use --out '' to disable saving."
    )
    parser.add_argument(
        "--no-show",
        action="store_true",
        help="Do not display plots interactively."
    )
    args = parser.parse_args()

    out_dir = args.out if args.out.strip() else None
    show = not args.no_show

    df = pd.read_csv(args.csv)
    df = validate_df(df)

    if df.empty:
        raise ValueError("No rows found in CSV.")

    plot_boxplots(df, out_dir=out_dir, show=show)


if __name__ == "__main__":
    main()
