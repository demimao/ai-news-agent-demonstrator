"""
llm_judge.py
============

Script to generate cluster summaries and mega summaries for LLM judge evaluation.

Usage:
    python -m evaluation.llm_judge --input_file data/input/llm_judge_eval/batch_001.json --batch_id 001
    python -m evaluation.llm_judge --input_dir data/input/llm_judge_eval --batch_range 001 010
"""

import json
import argparse
import asyncio
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import sys
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama, summarize_mega_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from topic_labeling.llama_topic_labeler import generate_cluster_topic_label
from concurrent.futures import ThreadPoolExecutor


def _process_single_cluster(
    cluster: dict,
    article_list_for_clustering: List[dict],
    article_by_url: dict,
) -> dict:
    """Process a single cluster synchronously (for use in thread pool)."""
    cluster_id = cluster["cluster_id"]
    article_urls = cluster["article_urls"]
    
    print(f"[CLUSTER_{cluster_id}] Processing {len(article_urls)} articles...")

    # Combine article texts for this cluster
    cluster_texts = [
        a["text"]
        for a in article_list_for_clustering
        if a["url"] in article_urls
    ]
    combined_text = " ".join(cluster_texts)

    # Generate cluster summary (must complete first)
    cluster_summary = summarize_cluster_with_llama(
        text=str(combined_text),
        language="en",
    )

    # Run topic label and category label in parallel (both depend on summary)
    import concurrent.futures
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        topic_future = executor.submit(
            lambda: generate_cluster_topic_label(cluster_summary=cluster_summary)
        )
        category_future = executor.submit(
            lambda: generate_cluster_label_with_llama(
                cluster_summary=cluster_summary,
                article_count=len(article_list_for_clustering),
                use_lda=True,
                is_noise_cluster=(cluster_id == -1),
            )
        )
        
        try:
            topic_label = topic_future.result()
        except Exception:
            topic_label = ""
        
        try:
            category_label = category_future.result()
        except Exception:
            category_label = "General News"

    return {
        "cluster_id": cluster_id,
        "category": category_label,
        "summary": cluster_summary,
        "topic_label": topic_label,
        "article_count": len(article_urls),
    }


async def process_articles(
    articles: List[Article],
    article_batch_id: str,
) -> Dict[str, Any]:
    """
    Process articles to generate cluster summaries and mega summary.
    
    Returns:
        Dictionary with cluster_summaries and mega_summary in the format:
        {
            "article_batch_id": "...",
            "cluster_summaries": {
                "cluster_1": {"category": "...", "summary": "..."},
                "cluster_2": {"category": "...", "summary": "..."},
                ...
            },
            "mega_summary": {"summary": "..."}
        }
    """
    print(f"\n{'='*60}")
    print(f"Processing batch: {article_batch_id}")
    print(f"Articles: {len(articles)}")
    print(f"{'='*60}\n")

    # Prepare articles for clustering
    article_by_url = {}
    article_list_for_clustering = []

    for art in articles:
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_by_url[art.url] = art
        article_list_for_clustering.append({
            "url": art.url,
            "text": text,
        })

    # Cluster articles
    print(f"Clustering {len(article_list_for_clustering)} articles...")
    
    # HDBSCAN requires min_cluster_size >= 2
    # For small batches, use 2 (will create fewer clusters but still work)
    min_cluster_size = 2
    clusters = cluster_articles(
        article_list_for_clustering, 
        method="hdbscan",
        min_cluster_size=min_cluster_size
    )
    
    # Count total articles in clusters
    total_clustered = sum(len(c.get("article_urls", [])) for c in clusters)
    print(f"Found {len(clusters)} clusters ({total_clustered}/{len(article_list_for_clustering)} articles clustered)\n")
    
    if total_clustered != len(article_list_for_clustering):
        print(f"⚠️  Warning: {len(article_list_for_clustering) - total_clustered} articles not assigned to clusters!")

    if not clusters:
        return {
            "article_batch_id": article_batch_id,
            "cluster_summaries": {},
            "mega_summary": {"summary": ""},
        }

    # Process clusters in parallel
    loop = asyncio.get_event_loop()
    
    with ThreadPoolExecutor(max_workers=min(5, len(clusters))) as executor:
        tasks = [
            loop.run_in_executor(
                executor,
                _process_single_cluster,
                cluster,
                article_list_for_clustering,
                article_by_url,
            )
            for cluster in clusters
        ]
        
        print(f"Processing {len(tasks)} clusters in parallel...")
        cluster_results = await asyncio.gather(*tasks)
        print("All clusters processed\n")

    # Format cluster summaries
    cluster_summaries = {}
    all_cluster_summaries_text = []
    total_articles_in_clusters = 0
    
    for i, cluster_data in enumerate(cluster_results, start=1):
        cluster_key = f"cluster_{i}"
        cluster_summaries[cluster_key] = {
            "category": cluster_data["category"],
            "summary": cluster_data["summary"],
        }
        all_cluster_summaries_text.append(cluster_data["summary"])
        total_articles_in_clusters += cluster_data["article_count"]
        print(f"✓ {cluster_key}: {cluster_data['category']} ({cluster_data['article_count']} articles)")
    
    print(f"\n📊 Summary: {len(articles)} input articles → {len(cluster_summaries)} clusters ({total_articles_in_clusters} articles in clusters)")
    if total_articles_in_clusters != len(articles):
        print(f"⚠️  Warning: {len(articles) - total_articles_in_clusters} articles not assigned to any cluster!")

    # Generate mega summary
    mega_summary_text = ""
    if all_cluster_summaries_text:
        print(f"\nGenerating mega summary from {len(cluster_summaries)} clusters...")
        combined_summaries = "\n\n".join(all_cluster_summaries_text)
        
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor() as executor:
            mega_summary_text = await loop.run_in_executor(
                executor,
                summarize_mega_with_llama,
                combined_summaries,
                len(cluster_summaries),
                "en",
            )
        print("✓ Mega summary generated\n")

    return {
        "article_batch_id": article_batch_id,
        "cluster_summaries": cluster_summaries,
        "mega_summary": {
            "summary": mega_summary_text,
        },
    }


def load_articles_from_json(file_path: Path) -> List[Article]:
    """Load articles from JSON file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle different input formats
    if isinstance(data, list):
        articles = data
    elif isinstance(data, dict) and "articles" in data:
        articles = data["articles"]
    else:
        raise ValueError(f"Unexpected JSON format in {file_path}")
    
    print(f"📄 Loaded {len(articles)} articles from {file_path.name}")
    
    # Validate articles
    valid_articles = []
    for i, article in enumerate(articles):
        try:
            art = Article(**article)
            valid_articles.append(art)
        except Exception as e:
            print(f"⚠️  Skipping invalid article {i+1}: {e}")
    
    print(f"✓ {len(valid_articles)} valid articles ready for processing\n")
    return valid_articles


def save_results(results: Dict[str, Any], output_path: Path):
    """Save results to JSON file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Results saved to: {output_path}")


async def process_single_file(input_file: Path, batch_id: str, output_dir: Path):
    """Process a single input file."""
    # Load articles
    articles = load_articles_from_json(input_file)
    
    # Process
    results = await process_articles(articles, batch_id)
    
    # Save results
    output_filename = f"{batch_id}_mega_summary.json"
    output_path = output_dir / output_filename
    save_results(results, output_path)
    
    return results


async def process_batch_range(input_dir: Path, output_dir: Path, start_batch: int, end_batch: int, parallel: bool = False):
    """
    Process multiple batches.
    
    Args:
        parallel: If True, process batches in parallel (faster but may overwhelm Ollama).
                 If False, process sequentially (safer, default).
    """
    import time
    
    # Collect all batch files first
    batch_files = []
    for batch_num in range(start_batch, end_batch + 1):
        batch_id = f"{batch_num:03d}"
        
        possible_names = [
            f"batch_{batch_id}.json",
            f"{batch_id}.json",
            f"input_{batch_id}.json",
        ]
        
        input_file = None
        for name in possible_names:
            candidate = input_dir / name
            if candidate.exists():
                input_file = candidate
                break
        
        if input_file:
            batch_files.append((batch_id, input_file))
        else:
            print(f"⚠️  Skipping batch {batch_id}: No input file found")
    
    if not batch_files:
        print("❌ No batch files found to process")
        return
    
    print(f"\n📊 Found {len(batch_files)} batches to process")
    print(f"⚡ Parallel mode: {'ON' if parallel else 'OFF (sequential)'}\n")
    
    start_time = time.time()
    
    if parallel:
        # Process batches in parallel (2 at a time to avoid overwhelming Ollama)
        semaphore = asyncio.Semaphore(2)  # Limit to 2 concurrent batches
        
        async def process_with_limit(batch_id: str, input_file: Path):
            async with semaphore:
                return await process_single_file(input_file, batch_id, output_dir)
        
        tasks = [process_with_limit(batch_id, input_file) for batch_id, input_file in batch_files]
        await asyncio.gather(*tasks, return_exceptions=True)
    else:
        # Process batches sequentially
        for batch_id, input_file in batch_files:
            try:
                await process_single_file(input_file, batch_id, output_dir)
            except Exception as e:
                print(f"❌ Error processing batch {batch_id}: {e}")
                continue
    
    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"✅ Processed {len(batch_files)} batches in {elapsed/60:.1f} minutes")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Generate cluster summaries and mega summaries for LLM judge evaluation"
    )
    parser.add_argument(
        "--input_file",
        type=str,
        help="Path to input JSON file with articles",
    )
    parser.add_argument(
        "--input_dir",
        type=str,
        help="Path to directory containing input files",
    )
    parser.add_argument(
        "--batch_id",
        type=str,
        help="Batch ID (e.g., '001') for single file processing",
    )
    parser.add_argument(
        "--batch_range",
        nargs=2,
        metavar=("START", "END"),
        type=int,
        help="Process batches from START to END (e.g., --batch_range 001 010)",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="data/output/llm_judge_eval",
        help="Output directory (default: data/output/llm_judge_eval)",
    )
    parser.add_argument(
        "--parallel",
        action="store_true",
        help="Process multiple batches in parallel (faster but may overwhelm Ollama)",
    )
    parser.add_argument(
        "--skip_mega",
        action="store_true",
        help="Skip mega summary generation (faster, only cluster summaries)",
    )
    
    args = parser.parse_args()
    
    # Determine input directory
    if args.input_dir:
        input_dir = Path(args.input_dir)
    elif args.input_file:
        input_dir = Path(args.input_file).parent
    else:
        input_dir = Path("data/input/llm_judge_eval")
    
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Process based on arguments
    if args.input_file and args.batch_id:
        # Single file processing
        input_file = Path(args.input_file)
        if not input_file.exists():
            print(f"❌ Input file not found: {input_file}")
            return
        
        asyncio.run(process_single_file(input_file, args.batch_id, output_dir))
    
    elif args.batch_range:
        # Batch range processing
        start, end = args.batch_range
        asyncio.run(process_batch_range(input_dir, output_dir, start, end, parallel=args.parallel))
    
    else:
        print("❌ Please provide either:")
        print("   --input_file <path> --batch_id <id>  (for single file)")
        print("   --input_dir <path> --batch_range <start> <end>  (for multiple files)")
        parser.print_help()


if __name__ == "__main__":
    main()
