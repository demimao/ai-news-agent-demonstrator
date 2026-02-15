#!/usr/bin/env python3
"""
Batch Mega Summary Evaluation Script

Processes mega summary evaluation requests from JSON files in data/input/eval/
and writes results to data/output/eval/.

Usage:
    python src/evaluation/evaluate_mega_batch.py [--file filename.json] [--all]

Examples:
    # Process all mega_*.json files
    python src/evaluation/evaluate_mega_batch.py --all

    # Process a specific file
    python src/evaluation/evaluate_mega_batch.py --file mega_example.json
"""

import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from uuid import uuid4

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.api.endpoints.evaluate_mega import (
    _get_judge_fn,
    _get_tone_judge_fn,
    _get_style_judge_fn,
    _aggregate_scores,
    _aggregate_optional_metric,
    DEFAULT_FALLBACK_MEAN,
    DEFAULT_TONE_FALLBACK,
    DEFAULT_STYLE_FALLBACK,
    EvaluateMegaResponse,
    JudgeResult,
)


def evaluate_mega_summary(
    mega_summary: str,
    cluster_summaries: Dict[str, str],
    request_id: str,
    cluster_article_ids: Optional[Dict[str, List[str]]] = None,
    evaluate_tone: bool = False,
    evaluate_style: bool = False,
    drop_fallbacks: bool = True,
) -> Dict[str, Any]:
    """
    Evaluate a mega summary using all 3 LLM judges.
    
    This function replicates the logic from evaluate_mega_endpoint
    but can be called directly without HTTP.
    """
    # Validate input
    if not mega_summary or not mega_summary.strip():
        raise ValueError("mega_summary cannot be empty")
    
    if not cluster_summaries or len(cluster_summaries) == 0:
        raise ValueError("cluster_summaries must contain at least 1 cluster")
    
    # Filter empty summaries
    valid_clusters = {
        cluster_id: summary.strip()
        for cluster_id, summary in cluster_summaries.items()
        if summary and summary.strip()
    }
    
    if not valid_clusters:
        raise ValueError("All cluster summaries are empty")
    
    # Format cluster summaries for evaluation
    cluster_summaries_formatted = {
        cluster_id: {"summary": summary}
        for cluster_id, summary in valid_clusters.items()
    }
    
    # Always use all 3 judges: qwen, mistral, gemma
    models_to_use = ["qwen", "mistral", "gemma"]
    
    try:
        # Format cluster summaries as source text
        source_parts = []
        for cluster_id, summary_obj in cluster_summaries_formatted.items():
            if isinstance(summary_obj, dict):
                cat = summary_obj.get("category", "")
                s = summary_obj.get("summary", "")
            else:
                cat, s = "", str(summary_obj)
            if s:
                header = f"[{cluster_id}]"
                if cat:
                    header += f" ({cat})"
                source_parts.append(f"{header}\n{s}")
        
        source_text = "\n\n---\n\n".join(source_parts)
        summary_text = mega_summary.strip()
        
        # Standard 4 metrics evaluation
        judge_results = []
        for model_name in models_to_use:
            try:
                judge_fn = _get_judge_fn(model_name)
                result = judge_fn(
                    source_text=source_text,
                    summary_text=summary_text,
                    return_meta=True,
                )
                
                judge_results.append({
                    "model": model_name,
                    "status": result.get("status", "unknown"),
                    "scores": result.get("scores"),
                    "error": result.get("error"),
                })
            except Exception as e:
                judge_results.append({
                    "model": model_name,
                    "status": "failed",
                    "scores": None,
                    "error": str(e),
                })
        
        # Aggregate standard scores
        aggregated_scores, num_used, overall_status, error_reasons = _aggregate_scores(
            judge_results,
            drop_fallbacks=drop_fallbacks,
        )
        
        # Optional tone evaluation
        tone_results = []
        tone_score = None
        tone_status = None
        tone_num_judges_used = None
        if evaluate_tone:
            for model_name in models_to_use:
                try:
                    tone_judge_fn = _get_tone_judge_fn(model_name)
                    result = tone_judge_fn(
                        source_text=source_text,
                        summary_text=summary_text,
                        return_meta=True,
                    )
                    
                    result_dict = result if isinstance(result, dict) else {
                        "score": result,
                        "status": "success",
                        "error": None
                    }
                    
                    tone_results.append({
                        "model": model_name,
                        "status": result_dict.get("status", "unknown"),
                        "score": result_dict.get("score"),
                        "error": result_dict.get("error"),
                    })
                except Exception as e:
                    tone_results.append({
                        "model": model_name,
                        "status": "failed",
                        "score": None,
                        "error": str(e),
                    })
            
            tone_score, tone_num_judges_used, tone_status, tone_errors = _aggregate_optional_metric(
                tone_results,
                "tone",
                DEFAULT_TONE_FALLBACK,
                drop_fallbacks=drop_fallbacks,
            )
            if tone_errors:
                error_reasons.extend([f"tone-{e}" for e in tone_errors])
        
        # Optional style evaluation
        style_results = []
        style_score = None
        style_status = None
        style_num_judges_used = None
        if evaluate_style:
            for model_name in models_to_use:
                try:
                    style_judge_fn = _get_style_judge_fn(model_name)
                    result = style_judge_fn(
                        source_text=source_text,
                        summary_text=summary_text,
                        return_meta=True,
                    )
                    
                    result_dict = result if isinstance(result, dict) else {
                        "score": result,
                        "status": "success",
                        "error": None
                    }
                    
                    style_results.append({
                        "model": model_name,
                        "status": result_dict.get("status", "unknown"),
                        "score": result_dict.get("score"),
                        "error": result_dict.get("error"),
                    })
                except Exception as e:
                    style_results.append({
                        "model": model_name,
                        "status": "failed",
                        "score": None,
                        "error": str(e),
                    })
            
            style_score, style_num_judges_used, style_status, style_errors = _aggregate_optional_metric(
                style_results,
                "style",
                DEFAULT_STYLE_FALLBACK,
                drop_fallbacks=drop_fallbacks,
            )
            if style_errors:
                error_reasons.extend([f"style-{e}" for e in style_errors])
        
        # Merge tone/style scores into individual results
        individual_results = []
        for r in judge_results:
            model_name = r["model"]
            tone_score_for_model = None
            style_score_for_model = None
            
            if evaluate_tone:
                tone_result = next((tr for tr in tone_results if tr["model"] == model_name), None)
                if tone_result and tone_result.get("score") is not None:
                    tone_score_for_model = int(tone_result["score"])
            
            if evaluate_style:
                style_result = next((sr for sr in style_results if sr["model"] == model_name), None)
                if style_result and style_result.get("score") is not None:
                    style_score_for_model = int(style_result["score"])
            
            individual_results.append(
                JudgeResult(
                    model=r["model"],
                    status=r.get("status", "unknown"),
                    scores={k: int(v) for k, v in r["scores"].items()} if r.get("scores") else None,
                    tone_score=tone_score_for_model,
                    style_score=style_score_for_model,
                    error=r.get("error"),
                )
            )
        
        response = EvaluateMegaResponse(
            request_id=request_id,
            status=overall_status,
            num_judges_used=num_used,
            scores=aggregated_scores,
            tone_score=tone_score,
            style_score=style_score,
            tone_status=tone_status,
            style_status=style_status,
            tone_num_judges_used=tone_num_judges_used,
            style_num_judges_used=style_num_judges_used,
            individual_results=individual_results,
            error_reasons=error_reasons if error_reasons else None,
            cluster_article_ids=cluster_article_ids,
            processed_at=datetime.utcnow().isoformat(),
        )
        
        return response.model_dump()
    
    except Exception as e:
        raise RuntimeError(f"Evaluation failed: {str(e)}")


def process_file(input_file: Path, output_dir: Path) -> Tuple[bool, str]:
    """Process a single input file and write result to output directory."""
    try:
        # Read input file
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Extract required fields
        mega_summary = data.get("mega_summary", "")
        cluster_summaries = data.get("cluster_summaries", {})
        
        # Extract optional fields
        cluster_article_ids = data.get("cluster_article_ids")
        evaluate_tone = data.get("evaluate_tone", False)
        evaluate_style = data.get("evaluate_style", False)
        drop_fallbacks = data.get("drop_fallbacks", True)
        
        # Generate request_id from filename and timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        request_id = f"{input_file.stem}_{timestamp}"
        
        # Evaluate
        result = evaluate_mega_summary(
            mega_summary=mega_summary,
            cluster_summaries=cluster_summaries,
            request_id=request_id,
            cluster_article_ids=cluster_article_ids,
            evaluate_tone=evaluate_tone,
            evaluate_style=evaluate_style,
            drop_fallbacks=drop_fallbacks,
        )
        
        # Write output file
        output_file = output_dir / f"{input_file.stem}_result.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        return True, f"✓ Processed {input_file.name} → {output_file.name}"
    
    except Exception as e:
        return False, f"✗ Failed {input_file.name}: {str(e)}"


def main():
    parser = argparse.ArgumentParser(
        description="Batch process mega summary evaluations from JSON files"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Process a specific file (e.g., mega_example.json)"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Process all mega_*.json files in input directory"
    )
    
    args = parser.parse_args()
    
    # Set up directories (scripts are in src/evaluation/, so go up 3 levels to project root)
    base_dir = Path(__file__).parent.parent.parent
    input_dir = base_dir / "data" / "input" / "eval"
    output_dir = base_dir / "data" / "output" / "eval"
    
    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine which files to process
    files_to_process = []
    
    if args.file:
        # Process specific file
        input_file = input_dir / args.file
        if not input_file.exists():
            print(f"Error: File not found: {input_file}")
            sys.exit(1)
        files_to_process = [input_file]
    elif args.all:
        # Process all mega_*.json files
        files_to_process = sorted(input_dir.glob("mega_*.json"))
        if not files_to_process:
            print(f"No mega_*.json files found in {input_dir}")
            sys.exit(0)
    else:
        parser.print_help()
        print("\nError: Must specify either --file or --all")
        sys.exit(1)
    
    # Process files
    print(f"Processing {len(files_to_process)} file(s)...\n")
    
    results = []
    for input_file in files_to_process:
        success, message = process_file(input_file, output_dir)
        results.append((success, message))
        print(message)
    
    # Summary
    print("\n" + "="*60)
    successful = sum(1 for s, _ in results if s)
    failed = len(results) - successful
    print(f"Summary: {successful} succeeded, {failed} failed")
    print(f"Results written to: {output_dir}")
    print("="*60)
    
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
