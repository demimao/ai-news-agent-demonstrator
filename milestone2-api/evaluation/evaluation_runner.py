"""
Evaluation runner (cluster-level + mega-level)

Reads:
- one cluster-eval input JSON and runs Qwen/Mistral/DeepSeek/Gemma as judges (cluster-level)
- one mega-eval input JSON and runs Qwen/Mistral/DeepSeek/Gemma as judges (mega-level)

Saves per-judge JSON results to data/evaluation/.

CLI usage:
- Standard mode (unchanged):
  - Choose model: qwen | mistral | deepseek | gemma
  - Choose level: cluster | mega
  - Evaluate one file (--input_file) or all matching files in a directory (--input_dir)

- Metric-only multi-model mode:
  - Provide --metric coherence|consistency|relevance|fluency
  - Provide --models qwen,mistral,gemma (any subset)
  - Must use --input_file (single file)
  - Prints per-model metric and mean

- Aggregate multi-model mode (NEW):
  - Provide --aggregate
  - Provide --models qwen,mistral,gemma (any subset)
  - Must use --input_file (single file)
  - Runs all selected models with return_meta=True, applies partial aggregation:
      - by default drops judges with status="fallback"
      - if all judges fallback -> returns DEFAULT fallback mean (3.0 for each metric)
  - Prints per-model status, per-model scores, num_judges_used, overall status, and aggregated means
"""

import argparse
import json
import os
from datetime import datetime
from typing import Callable, Dict, Any, Tuple, List

from src.evaluation.llm_judge import (
    judge_with_qwen,
    judge_with_mistral,
    judge_with_deepseek,
    judge_with_gemma,
)

CLUSTER_INPUT_PATH = "data/input/001_cluster_cluster_7_global_politics.json"
MEGA_INPUT_PATH = "data/input/001_mega_summary.json"
OUTPUT_DIR = "data/evaluation"

# Must match llm_judge.py defaults (kept here to avoid importing internal constants)
DEFAULT_FALLBACK_MEAN: Dict[str, float] = {
    "coherence": 3.0,
    "consistency": 3.0,
    "relevance": 3.0,
    "fluency": 3.0,
}


def _require_token() -> None:
    backend = os.getenv("JUDGE_BACKEND", "ollama").strip().lower()
    if backend == "hf" and not os.getenv("HF_TOKEN"):
        raise RuntimeError("HF_TOKEN not set (required when JUDGE_BACKEND=hf)")


def _load_cluster_input(path: str) -> Tuple[dict, str, str]:
    """
    Returns: (raw_record, source_text, summary_text)

    Expected input (cluster-level):
    - cluster_summary: either {"summary": "..."} or "..."
    - source_articles: list of {"text": "...", ...}
    """
    with open(path, "r", encoding="utf-8") as f:
        record = json.load(f)

    cs = record.get("cluster_summary")
    if isinstance(cs, dict):
        summary_text = (cs.get("summary") or "").strip()
    elif isinstance(cs, str):
        summary_text = cs.strip()
    else:
        summary_text = ""

    if not summary_text:
        raise ValueError(f"Missing cluster_summary in input file: {path}")

    articles = record.get("source_articles", [])
    if not isinstance(articles, list) or len(articles) == 0:
        raise ValueError(f"Missing source_articles in input file: {path}")

    parts: List[str] = []
    for a in articles:
        if not isinstance(a, dict):
            continue
        t = (a.get("text") or "").strip()
        if t:
            parts.append(t)

    source_text = "\n\n---\n\n".join(parts).strip()
    if not source_text:
        raise ValueError(f"source_articles found but all texts are empty in: {path}")

    return record, source_text, summary_text


def _load_mega_input(path: str) -> Tuple[dict, str, str]:
    """
    Returns: (raw_record, source_text, summary_text)

    Expected mega-level input:
    {
      "article_batch_id": "...",
      "cluster_summaries": {
        "cluster_0": {"category": "...", "summary": "..."},
        ...
      },
      "mega_summary": {"summary": "..."}   OR   "mega_summary": "..."
    }

    SOURCE for mega summary = concatenation of cluster summaries text
    Summary to evaluate = mega_summary
    """
    with open(path, "r", encoding="utf-8") as f:
        record = json.load(f)

    ms = record.get("mega_summary")
    if isinstance(ms, dict):
        summary_text = (ms.get("summary") or "").strip()
    elif isinstance(ms, str):
        summary_text = ms.strip()
    else:
        summary_text = ""

    if not summary_text:
        raise ValueError(f"Missing mega_summary in input file: {path}")

    cluster_summaries = record.get("cluster_summaries", {})
    if not isinstance(cluster_summaries, dict) or len(cluster_summaries) == 0:
        raise ValueError(f"Missing cluster_summaries in input file: {path}")

    parts: List[str] = []
    for cluster_id, obj in cluster_summaries.items():
        if isinstance(obj, dict):
            cat = (obj.get("category") or "").strip()
            s = (obj.get("summary") or "").strip()
        else:
            cat, s = "", str(obj).strip()

        if s:
            header = f"[{cluster_id}]"
            if cat:
                header += f" ({cat})"
            parts.append(f"{header}\n{s}")

    source_text = "\n\n---\n\n".join(parts).strip()
    if not source_text:
        raise ValueError(f"cluster_summaries found but all summaries are empty in: {path}")

    return record, source_text, summary_text


def _truncate_text(text: str, *, max_chars: int, suffix: str = "\n\n[TRUNCATED]\n") -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    keep = max_chars - len(suffix)
    if keep <= 0:
        return suffix.strip()
    return text[:keep].rstrip() + suffix


def _run_one_judge(
    model_name: str,
    judge_fn: Callable[..., Dict[str, Any]],
    source_text: str,
    summary_text: str,
    meta: dict,
    save: bool = True,
) -> Dict[str, Any]:
    _require_token()

    # ---- guardrail against context overflow ----
    source_text = _truncate_text(source_text, max_chars=90000)
    summary_text = _truncate_text(summary_text, max_chars=12000)

    print(f"Running {model_name} judge...")
    result = judge_fn(
        source_text=source_text,
        summary_text=summary_text,
        run_name=meta.get("input_path"),
        level=meta.get("eval_level"),
        article_batch_id=meta.get("article_batch_id"),
        cluster_id=meta.get("cluster_id"),
        category=meta.get("category"),
    )

    print(f"\n{model_name} judge result:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    if save:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        level = meta.get("eval_level", "cluster")
        cluster_id = meta.get("cluster_id", "NA")
        batch_id = meta.get("article_batch_id", "unknown")

        out_path = f"{OUTPUT_DIR}/{model_name.lower()}_{level}_eval_{batch_id}_{cluster_id}_{ts}.json"

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "meta": meta,
                    "source": source_text,
                    "summary": summary_text,
                    "judge": model_name,
                    "judge_result": result,
                },
                f,
                indent=2,
                ensure_ascii=False,
            )
        print(f"\nSaved to: {out_path}")

    return result


def _run_cluster_judge(
    model_name: str,
    judge_fn: Callable[..., Dict[str, Any]],
    *,
    input_path: str = CLUSTER_INPUT_PATH,
    save: bool = True,
) -> Dict[str, Any]:
    record, source_text, summary_text = _load_cluster_input(input_path)

    meta = {
        "article_batch_id": record.get("article_batch_id", "unknown"),
        "cluster_id": record.get("cluster_id", "unknown"),
        "category": record.get("category", "unknown"),
        "eval_level": "cluster",
        "input_path": input_path,
    }

    return _run_one_judge(
        model_name=model_name,
        judge_fn=judge_fn,
        source_text=source_text,
        summary_text=summary_text,
        meta=meta,
        save=save,
    )


def _run_mega_judge(
    model_name: str,
    judge_fn: Callable[..., Dict[str, Any]],
    *,
    input_path: str = MEGA_INPUT_PATH,
    save: bool = True,
) -> Dict[str, Any]:
    record, source_text, summary_text = _load_mega_input(input_path)

    meta = {
        "article_batch_id": record.get("article_batch_id", "unknown"),
        "cluster_id": "NA",
        "eval_level": "mega",
        "input_path": input_path,
        "num_clusters": len(record.get("cluster_summaries", {})),
    }

    return _run_one_judge(
        model_name=model_name,
        judge_fn=judge_fn,
        source_text=source_text,
        summary_text=summary_text,
        meta=meta,
        save=save,
    )


def _get_judge(model_name: str) -> Tuple[str, Callable[..., Dict[str, Any]]]:
    m = model_name.strip().lower()
    if m == "qwen":
        return "qwen", judge_with_qwen
    if m == "mistral":
        return "mistral", judge_with_mistral
    if m == "deepseek":
        return "deepseek", judge_with_deepseek
    if m == "gemma":
        return "gemma", judge_with_gemma
    raise ValueError("Unknown --model. Choose from: qwen, mistral, deepseek, gemma")


def _list_input_files_for_level(input_dir: str, level: str) -> List[str]:
    """
    level='cluster' -> all .json excluding 'mega' in filename
    level='mega'    -> all .json including 'mega' in filename
    """
    if not os.path.isdir(input_dir):
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    paths: List[str] = []
    for name in os.listdir(input_dir):
        if not name.endswith(".json"):
            continue
        lower = name.lower()
        if level == "cluster":
            if "mega" in lower:
                continue
        elif level == "mega":
            if "mega" not in lower:
                continue
        else:
            raise ValueError("level must be 'cluster' or 'mega'")
        paths.append(os.path.join(input_dir, name))

    paths.sort()
    if not paths:
        raise FileNotFoundError(f"No matching {level} input files found in: {input_dir}")
    return paths


def _run_for_paths(
    *,
    model_name: str,
    judge_fn: Callable[..., Dict[str, Any]],
    level: str,
    paths: List[str],
    save: bool,
    fail_fast: bool,
) -> None:
    print(f"Model: {model_name} | Level: {level} | Files: {len(paths)} | Save: {save}")
    for i, path in enumerate(paths, start=1):
        print(f"\n[{i}/{len(paths)}] Evaluating: {path}")
        try:
            if level == "cluster":
                _run_cluster_judge(model_name, judge_fn, input_path=path, save=save)
            elif level == "mega":
                _run_mega_judge(model_name, judge_fn, input_path=path, save=save)
            else:
                raise ValueError("level must be 'cluster' or 'mega'")
        except Exception as e:
            print(f"ERROR on {path}: {e}")
            if fail_fast:
                raise


# -----------------------------
# Metric-only multi-model mode
# -----------------------------
def _run_metric_across_models(
    *,
    level: str,
    input_file: str,
    metric: str,
    models: List[str],
) -> None:
    """
    Run multiple judge models on the same input file and print only one metric per model + mean.
    This does NOT save per-judge JSON files (by design); it is a fast inspection mode.
    """
    _require_token()

    metric = (metric or "").strip().lower()
    allowed_metrics = {"coherence", "consistency", "relevance", "fluency"}
    if metric not in allowed_metrics:
        raise ValueError(f"--metric must be one of: {sorted(allowed_metrics)}")

    lvl = (level or "").strip().lower()
    if lvl not in {"cluster", "mega"}:
        raise ValueError("--level must be cluster or mega")

    # Load input
    if lvl == "cluster":
        record, source_text, summary_text = _load_cluster_input(input_file)
        meta = {
            "article_batch_id": record.get("article_batch_id", "unknown"),
            "cluster_id": record.get("cluster_id", "unknown"),
            "category": record.get("category", "unknown"),
            "eval_level": "cluster",
            "input_path": input_file,
        }
    else:
        record, source_text, summary_text = _load_mega_input(input_file)
        meta = {
            "article_batch_id": record.get("article_batch_id", "unknown"),
            "cluster_id": "NA",
            "category": "NA",
            "eval_level": "mega",
            "input_path": input_file,
        }

    # Apply same truncation guardrails
    source_text = _truncate_text(source_text, max_chars=90000)
    summary_text = _truncate_text(summary_text, max_chars=12000)

    # Available judges
    judge_map: Dict[str, Callable[..., Dict[str, Any]]] = {
        "qwen": judge_with_qwen,
        "mistral": judge_with_mistral,
        "deepseek": judge_with_deepseek,
        "gemma": judge_with_gemma,
    }

    chosen_models = [m.strip().lower() for m in models if m.strip()]
    if not chosen_models:
        raise ValueError("--models is empty")
    for m in chosen_models:
        if m not in judge_map:
            raise ValueError(f"Unknown model in --models: {m}. Choose from: {sorted(judge_map.keys())}")

    scores: Dict[str, int] = {}
    for m in chosen_models:
        print(f"Running {m} judge (metric-only: {metric})...")
        res = judge_map[m](
            source_text=source_text,
            summary_text=summary_text,
            run_name=meta.get("input_path"),
            level=meta.get("eval_level"),
            article_batch_id=meta.get("article_batch_id"),
            cluster_id=meta.get("cluster_id"),
            category=meta.get("category"),
        )
        scores[m] = int(res[metric])

    mean_val = round(sum(scores.values()) / len(scores),2)

    print("\n" + "=" * 60)
    print(f"INPUT  : {input_file}")
    print(f"LEVEL  : {lvl}")
    print(f"METRIC : {metric}")
    print("-" * 60)
    for m in chosen_models:
        print(f"{m:<10} : {scores[m]}")
    print("-" * 60)
    print(f"MEAN ({len(chosen_models)} models): {mean_val:.2f}")
    print("=" * 60 + "\n")


# -----------------------------
# Aggregate multi-model mode (partial aggregation)
# -----------------------------
def _run_aggregate_across_models(
    *,
    level: str,
    input_file: str,
    models: List[str],
    drop_fallbacks: bool,
) -> None:
    """
    Run multiple judge models on the same input file and aggregate across 4 metrics.

    Policy:
      - Run each judge with return_meta=True (status + debug pointers)
      - If drop_fallbacks=True: exclude judges with status="fallback"
      - Aggregate = mean across remaining judges per metric
      - If no judges remain -> DEFAULT_FALLBACK_MEAN
    """
    _require_token()

    lvl = (level or "").strip().lower()
    if lvl not in {"cluster", "mega"}:
        raise ValueError("--level must be cluster or mega")

    # Load input
    if lvl == "cluster":
        record, source_text, summary_text = _load_cluster_input(input_file)
        meta = {
            "article_batch_id": record.get("article_batch_id", "unknown"),
            "cluster_id": record.get("cluster_id", "unknown"),
            "category": record.get("category", "unknown"),
            "eval_level": "cluster",
            "input_path": input_file,
        }
    else:
        record, source_text, summary_text = _load_mega_input(input_file)
        meta = {
            "article_batch_id": record.get("article_batch_id", "unknown"),
            "cluster_id": "NA",
            "category": "NA",
            "eval_level": "mega",
            "input_path": input_file,
        }

    source_text = _truncate_text(source_text, max_chars=90000)
    summary_text = _truncate_text(summary_text, max_chars=12000)

    judge_map: Dict[str, Callable[..., Dict[str, Any]]] = {
        "qwen": judge_with_qwen,
        "mistral": judge_with_mistral,
        "deepseek": judge_with_deepseek,
        "gemma": judge_with_gemma,
    }

    chosen_models = [m.strip().lower() for m in models if m.strip()]
    if not chosen_models:
        raise ValueError("--models is empty")
    for m in chosen_models:
        if m not in judge_map:
            raise ValueError(f"Unknown model in --models: {m}. Choose from: {sorted(judge_map.keys())}")

    per_model: Dict[str, Dict[str, Any]] = {}
    used_models: List[str] = []

    for m in chosen_models:
        print(f"Running {m} judge (aggregate mode)...")
        res = judge_map[m](
            source_text=source_text,
            summary_text=summary_text,
            run_name=meta.get("input_path"),
            level=meta.get("eval_level"),
            article_batch_id=meta.get("article_batch_id"),
            cluster_id=meta.get("cluster_id"),
            category=meta.get("category"),
            return_meta=True,  # <-- requires updated llm_judge.py
        )
        per_model[m] = res
        status = (res.get("status") or "").lower()
        if (not drop_fallbacks) or status != "fallback":
            used_models.append(m)

    metrics = ["coherence", "consistency", "relevance", "fluency"]

    if not used_models:
        agg = dict(DEFAULT_FALLBACK_MEAN)
        overall_status = "fallback"
    else:
        agg: Dict[str, float] = {}
        for k in metrics:
            agg[k] = round(sum(float(per_model[m]["scores"][k]) for m in used_models) / float(len(used_models)), 2)
        overall_status = "success" if len(used_models) == len(chosen_models) else "partial"

    print("\n" + "=" * 70)
    print(f"INPUT  : {input_file}")
    print(f"LEVEL  : {lvl}")
    print(f"MODELS : {', '.join(chosen_models)}")
    print(f"USED   : {len(used_models)}/{len(chosen_models)} (drop_fallbacks={drop_fallbacks})")
    print(f"STATUS : {overall_status}")
    print("-" * 70)

    for m in chosen_models:
        r = per_model[m]
        status = r.get("status")
        scores = r.get("scores")
        debug = r.get("debug")
        print(f"{m:<10} status={str(status):<9} scores={scores} debug={debug}")

    print("-" * 70)
    print("AGGREGATED (mean over used models):")
    print(json.dumps(agg, indent=2, ensure_ascii=False))
    print("=" * 70 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluation runner for cluster-level and mega-level inputs (CLI).",
    )

    # Standard mode args (unchanged)
    parser.add_argument(
        "--model",
        choices=["qwen", "mistral", "deepseek", "gemma"],
        help="Which judge model to use (standard mode). Required only in standard mode.",
    )

    parser.add_argument(
        "--level",
        required=True,
        choices=["cluster", "mega"],
        help="Which evaluation level to run.",
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input_file", type=str, help="Evaluate a single input JSON file.")
    group.add_argument("--input_dir", type=str, help="Evaluate all matching input JSON files in a directory.")

    parser.add_argument(
        "--save",
        dest="save",
        action="store_true",
        help="Save results to data/evaluation (default).",
    )
    parser.add_argument(
        "--no_save",
        dest="save",
        action="store_false",
        help="Do not save results.",
    )
    parser.set_defaults(save=True)

    parser.add_argument(
        "--fail_fast",
        action="store_true",
        help="Stop immediately on the first error.",
    )

    # Metric-only multi-model mode args
    parser.add_argument(
        "--metric",
        choices=["coherence", "consistency", "relevance", "fluency"],
        help="If provided, run metric-only mode across multiple models (requires --input_file).",
    )
    parser.add_argument(
        "--models",
        type=str,
        default="qwen,mistral,gemma",
        help="Comma-separated list for multi-model modes, e.g. qwen,mistral,gemma (any subset).",
    )

    # Aggregate multi-model mode args (NEW)
    parser.add_argument(
        "--aggregate",
        action="store_true",
        help="Run aggregate mode across multiple models (requires --input_file).",
    )
    parser.add_argument(
        "--keep_fallbacks",
        action="store_true",
        help="In aggregate mode, do NOT drop fallback judges; include them in the mean.",
    )

    args = parser.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]

    # -----------------------------
    # Aggregate multi-model mode
    # -----------------------------
    if args.aggregate:
        if not args.input_file:
            raise ValueError("--aggregate mode requires --input_file (not --input_dir).")
        _run_aggregate_across_models(
            level=args.level,
            input_file=args.input_file,
            models=models,
            drop_fallbacks=not args.keep_fallbacks,
        )
        return

    # -----------------------------
    # Metric-only multi-model mode
    # -----------------------------
    if args.metric:
        if not args.input_file:
            raise ValueError("--metric mode requires --input_file (not --input_dir).")
        _run_metric_across_models(
            level=args.level,
            input_file=args.input_file,
            metric=args.metric,
            models=models,
        )
        return
    if not args.model:
        raise ValueError(
            "--model is required in standard mode "
            "(omit --aggregate / --metric or provide --model)"
        )

    # -----------------------------
    # Standard mode (existing behavior)
    # -----------------------------
    model_name, judge_fn = _get_judge(args.model)
    level = args.level

    if args.input_file:
        paths = [args.input_file]
    else:
        paths = _list_input_files_for_level(args.input_dir, level=level)

    _run_for_paths(
        model_name=model_name,
        judge_fn=judge_fn,
        level=level,
        paths=paths,
        save=args.save,
        fail_fast=args.fail_fast,
    )


if __name__ == "__main__":
    main()
