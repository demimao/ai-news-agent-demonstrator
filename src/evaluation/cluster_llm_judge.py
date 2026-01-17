"""
cluster_llm_judge.py
====================

Script to generate cluster summaries and extract specific clusters by category
for LLM judge evaluation.

Usage:
    # Process and extract a specific cluster by category
    python -m evaluation.cluster_llm_judge \
        --input_file data/input/llm_judge_eval/batch_001.json \
        --batch_id 001 \
        --category "Global Politics"
    
    # Process all batches and extract clusters by category
    python -m evaluation.cluster_llm_judge \
        --input_dir data/input/llm_judge_eval \
        --batch_range 1 10 \
        --category "Global Politics"
    
    # List all available categories in a batch
    python -m evaluation.cluster_llm_judge \
        --input_file data/input/llm_judge_eval/batch_001.json \
        --batch_id 001 \
        --list_categories
"""

import json
import argparse
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from api.schemas import Article
from llm_engine.summarizer_llama import summarize_cluster_with_llama
from clustering.cluster_pipeline import cluster_articles
from topic_labeling.llama_lda_pipeline import generate_cluster_label_with_llama
from topic_labeling.llama_topic_labeler import generate_cluster_topic_label
from concurrent.futures import ThreadPoolExecutor
import concurrent.futures


def _process_single_cluster_with_articles(
    cluster: dict,
    article_list_for_clustering: List[dict],
    article_map: dict,
    cluster_index: Optional[int] = None,
    total_clusters: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Process a single cluster synchronously (for use in thread pool)."""
    import time
    start_time = time.time()
    
    cluster_id = cluster["cluster_id"]
    # Support both 'article_ids' and 'article_urls' for backward compatibility
    article_ids = cluster.get("article_ids") or cluster.get("article_urls", [])
    
    progress_str = f"[{cluster_index}/{total_clusters}]" if cluster_index is not None else ""
    print(f"📦 {progress_str} CLUSTER_{cluster_id}: Starting ({len(article_ids)} articles)")

    if not article_ids:
        return None

    # Combine article texts for this cluster
    print(f"   └─ Combining texts from {len(article_ids)} articles...")
    cluster_texts = [
        a["text"]
        for a in article_list_for_clustering
        if (a.get("id") or a.get("url")) in article_ids
    ]
    combined_text = " ".join(cluster_texts).strip()
    text_length = len(combined_text)
    print(f"   └─ Combined text length: {text_length:,} characters")

    if not combined_text:
        return None

    # Get articles for this cluster
    print(f"   └─ Extracting article objects...")
    articles_in_cluster = [
        article_map[aid]
        for aid in article_ids 
        if aid in article_map
    ]

    if not articles_in_cluster:
        return None

    # Generate cluster summary
    print(f"   └─ Generating cluster summary with LLaMA...")
    summary_start = time.time()
    cluster_summary = summarize_cluster_with_llama(
        text=str(combined_text),
        language="en",
    )
    summary_time = time.time() - summary_start
    print(f"   └─ ✓ Summary generated ({summary_time:.1f}s, {len(cluster_summary):,} chars)")

    # Run topic label and category label in parallel
    print(f"   └─ Generating topic and category labels in parallel...")
    label_start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        topic_future = executor.submit(
            lambda: generate_cluster_topic_label(cluster_summary=cluster_summary)
        )
        category_future = executor.submit(
            lambda: generate_cluster_label_with_llama(
                cluster_summary=cluster_summary,
                article_count=len(articles_in_cluster),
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
    
    label_time = time.time() - label_start
    total_time = time.time() - start_time
    print(f"   └─ ✓ Labels generated ({label_time:.1f}s) - Category: {category_label}")
    print(f"   └─ ✓ CLUSTER_{cluster_id} completed in {total_time:.1f}s\n")

    return {
        "cluster_id": cluster_id,
        "category": category_label,
        "summary": cluster_summary,
        "topic_label": topic_label,
        "articles": articles_in_cluster,
        "article_count": len(articles_in_cluster),
    }


async def process_articles(
    articles: List[Article],
    article_batch_id: str,
    target_category: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Process articles to generate cluster summaries.
    
    Args:
        articles: List of articles to process
        article_batch_id: Batch identifier
        target_category: If provided, only return clusters matching this category
    
    Returns:
        Dictionary with cluster information including articles
    """
    import time
    pipeline_start = time.time()
    
    print(f"\n{'='*60}")
    print(f"🚀 Processing batch: {article_batch_id}")
    print(f"📄 Total articles: {len(articles)}")
    if target_category:
        print(f"🎯 Target category: {target_category}")
    print(f"{'='*60}\n")

    # Stage 1: Prepare articles for clustering
    print(f"📋 Stage 1/3: Preparing articles for clustering...")
    prep_start = time.time()
    article_map = {}
    article_list_for_clustering = []

    for i, art in enumerate(articles, 1):
        text = f"{art.title}. {art.body}".strip() if art.title else art.body.strip()
        article_map[art.id] = art
        article_list_for_clustering.append({
            "id": art.id,
            "text": text,
        })
        if i % 50 == 0 or i == len(articles):
            print(f"   └─ Prepared {i}/{len(articles)} articles...")
    
    prep_time = time.time() - prep_start
    print(f"   └─ ✓ Preparation complete ({prep_time:.1f}s)\n")

    # Stage 2: Cluster articles
    print(f"🔗 Stage 2/3: Clustering articles...")
    cluster_start = time.time()
    print(f"   └─ Generating embeddings and clustering {len(article_list_for_clustering)} articles...")
    
    # Try HDBSCAN first
    min_cluster_size = 2
    clusters = cluster_articles(
        article_list_for_clustering,
        method="hdbscan",
        min_cluster_size=min_cluster_size
    )
    
    cluster_time = time.time() - cluster_start
    total_clustered = sum(len(c.get("article_ids") or c.get("article_urls", [])) for c in clusters)
    
    # If HDBSCAN produces too few clusters (1 or 2), fallback to KMeans
    num_articles = len(article_list_for_clustering)
    min_expected_clusters = max(3, int(num_articles / 50))  # At least 3, or ~1 cluster per 50 articles
    
    if len(clusters) < min_expected_clusters and num_articles >= 10:
        print(f"   └─ ⚠️  HDBSCAN found only {len(clusters)} cluster(s), expected at least {min_expected_clusters}")
        print(f"   └─ Switching to KMeans for better cluster granularity...")
        
        # Use KMeans with a reasonable number of clusters
        # Heuristic: sqrt of article count, but between 5 and 20
        import math
        n_clusters = max(5, min(20, int(math.sqrt(num_articles))))
        print(f"   └─ Using KMeans with {n_clusters} clusters...")
        
        clusters = cluster_articles(
            article_list_for_clustering,
            method="kmeans",
            n_clusters=n_clusters
        )
        
        cluster_time = time.time() - cluster_start
        total_clustered = sum(len(c.get("article_ids") or c.get("article_urls", [])) for c in clusters)
        
        # If KMeans also produces too few clusters, document it for evaluation
        if len(clusters) < min_expected_clusters:
            print(f"   └─ ⚠️  KMeans also found only {len(clusters)} cluster(s)")
            print(f"   └─ ⚠️  Articles appear to be semantically very similar or duplicate")
            print(f"   └─ ⚠️  This is valuable evaluation data - clustering quality may be limited")
            print(f"   └─ ✓ Using {len(clusters)} cluster(s) as found by clustering algorithms")
            print(f"   └─ Found {len(clusters)} clusters ({total_clustered}/{len(article_list_for_clustering)} articles clustered)\n")
        else:
            print(f"   └─ ✓ KMeans clustering complete ({cluster_time:.1f}s)")
            print(f"   └─ Found {len(clusters)} clusters ({total_clustered}/{len(article_list_for_clustering)} articles clustered)\n")
    else:
        print(f"   └─ ✓ Clustering complete ({cluster_time:.1f}s)")
        print(f"   └─ Found {len(clusters)} clusters ({total_clustered}/{len(article_list_for_clustering)} articles clustered)\n")
    
    if total_clustered != len(article_list_for_clustering):
        print(f"⚠️  Warning: {len(article_list_for_clustering) - total_clustered} articles not assigned to clusters!\n")

    if not clusters:
        return {
            "article_batch_id": article_batch_id,
            "clusters": [],
            "available_categories": [],
        }

    # Stage 3: Process clusters in parallel
    print(f"📝 Stage 3/3: Processing {len(clusters)} clusters...")
    process_start = time.time()
    loop = asyncio.get_event_loop()
    
    with ThreadPoolExecutor(max_workers=min(5, len(clusters))) as executor:
        tasks = [
            loop.run_in_executor(
                executor,
                _process_single_cluster_with_articles,
                cluster,
                article_list_for_clustering,
                article_map,
                i + 1,  # cluster_index
                len(clusters),  # total_clusters
            )
            for i, cluster in enumerate(clusters)
        ]
        
        print(f"   └─ Processing {len(tasks)} clusters in parallel (max 5 concurrent)...")
        cluster_results = await asyncio.gather(*tasks)
    
    process_time = time.time() - process_start
    print(f"   └─ ✓ All clusters processed ({process_time:.1f}s)\n")

    # Filter out None results
    print(f"📊 Formatting results...")
    valid_clusters = [r for r in cluster_results if r is not None]
    
    # Collect available categories
    available_categories = list(set(c["category"] for c in valid_clusters))
    print(f"   └─ Found {len(valid_clusters)} valid clusters")
    print(f"   └─ Available categories: {', '.join(available_categories)}\n")
    
    # Add metadata about clustering quality
    # Calculate expected clusters based on article count
    num_articles = len(article_list_for_clustering)
    min_expected_clusters = max(3, int(num_articles / 50))
    clustering_quality = "good" if len(valid_clusters) >= min_expected_clusters else "limited"
    
    total_time = time.time() - pipeline_start
    print(f"{'='*60}")
    print(f"✅ Pipeline complete in {total_time:.1f}s ({total_time/60:.1f} minutes)")
    print(f"{'='*60}\n")
    
    # Filter by target category if specified
    if target_category:
        matching_clusters = [
            c for c in valid_clusters
            if c["category"].lower() == target_category.lower()
        ]
        
        if not matching_clusters:
            print(f"⚠️  No clusters found with category '{target_category}'")
            print(f"Available categories: {', '.join(available_categories)}")
            return {
                "article_batch_id": article_batch_id,
                "clusters": [],
                "available_categories": available_categories,
            }
        
        # Select the most representative cluster (largest one with most articles)
        selected_cluster = max(matching_clusters, key=lambda c: c["article_count"])
        
        if len(matching_clusters) > 1:
            print(f"📊 Found {len(matching_clusters)} clusters with category '{target_category}'")
            print(f"✓ Selected most representative cluster_{selected_cluster['cluster_id']} "
                  f"({selected_cluster['article_count']} articles)")
        else:
            print(f"✓ Selected cluster_{selected_cluster['cluster_id']} with category '{selected_cluster['category']}'")
        
        # Format output
        cluster_key = f"cluster_{selected_cluster['cluster_id']}"
        
        # Format source articles
        source_articles = []
        for i, article in enumerate(selected_cluster["articles"], start=1):
            source_articles.append({
                "article_id": f"a_{i:04d}",
                "title": article.title,
                "text": article.body,
            })
        
        return {
            "article_batch_id": article_batch_id,
            "cluster_id": cluster_key,
            "category": selected_cluster["category"],
            "topic_label": selected_cluster.get("topic_label", ""),
            "article_count": len(source_articles),
            "clustering_quality": clustering_quality,  # "good" or "limited" - indicates if clustering found expected number of clusters
            "cluster_summary": {
                "summary": selected_cluster["summary"],
            },
            "source_articles": source_articles,
        }
    
    # If no target category, return all clusters with their info
    return {
        "article_batch_id": article_batch_id,
        "clustering_quality": clustering_quality,  # "good" or "limited" - indicates if clustering found expected number of clusters
        "clusters": valid_clusters,
        "available_categories": available_categories,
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


async def process_single_file(
    input_file: Path,
    batch_id: str,
    output_dir: Path,
    target_category: Optional[str] = None,
    list_categories: bool = False,
):
    """Process a single input file."""
    # Load articles
    articles = load_articles_from_json(input_file)
    
    # Process
    results = await process_articles(articles, batch_id, target_category)
    
    # If listing categories, just print and return
    if list_categories:
        if "available_categories" in results:
            print(f"\n📋 Available categories in batch {batch_id}:")
            for cat in results["available_categories"]:
                clusters_in_cat = [
                    c for c in results.get("clusters", [])
                    if c["category"] == cat
                ]
                print(f"  - {cat}: {len(clusters_in_cat)} cluster(s)")
        return results
    
    # Save results
    if target_category and "cluster_id" in results:
        # Single cluster output
        output_filename = f"{batch_id}_cluster_{results['cluster_id']}_{target_category.lower().replace(' ', '_')}.json"
    else:
        # All clusters output
        output_filename = f"{batch_id}_all_clusters.json"
    
    output_path = output_dir / output_filename
    save_results(results, output_path)
    
    return results


async def process_batch_range(
    input_dir: Path,
    output_dir: Path,
    start_batch: int,
    end_batch: int,
    target_category: Optional[str] = None,
    parallel: bool = False,
):
    """Process multiple batches."""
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
    if target_category:
        print(f"🎯 Extracting clusters with category: {target_category}")
    print(f"⚡ Parallel mode: {'ON' if parallel else 'OFF (sequential)'}\n")
    
    start_time = time.time()
    
    if parallel:
        semaphore = asyncio.Semaphore(2)
        
        async def process_with_limit(batch_id: str, input_file: Path):
            async with semaphore:
                return await process_single_file(
                    input_file, batch_id, output_dir, target_category
                )
        
        tasks = [process_with_limit(batch_id, input_file) for batch_id, input_file in batch_files]
        await asyncio.gather(*tasks, return_exceptions=True)
    else:
        for batch_id, input_file in batch_files:
            try:
                await process_single_file(input_file, batch_id, output_dir, target_category)
            except Exception as e:
                print(f"❌ Error processing batch {batch_id}: {e}")
                continue
    
    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"✅ Processed {len(batch_files)} batches in {elapsed/60:.1f} minutes")
    print(f"{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Generate cluster summaries and extract specific clusters by category"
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
        help="Process batches from START to END (e.g., --batch_range 1 10)",
    )
    parser.add_argument(
        "--category",
        type=str,
        help="Category to filter clusters (e.g., 'Global Politics', 'Economics')",
    )
    parser.add_argument(
        "--list_categories",
        action="store_true",
        help="List all available categories in the batch",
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
        help="Process multiple batches in parallel",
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
        
        asyncio.run(process_single_file(
            input_file,
            args.batch_id,
            output_dir,
            args.category,
            args.list_categories
        ))
    
    elif args.batch_range:
        # Batch range processing
        start, end = args.batch_range
        asyncio.run(process_batch_range(
            input_dir,
            output_dir,
            start,
            end,
            args.category,
            args.parallel
        ))
    
    else:
        print("❌ Please provide either:")
        print("   --input_file <path> --batch_id <id> [--category <cat>] [--list_categories]")
        print("   --input_dir <path> --batch_range <start> <end> [--category <cat>]")
        parser.print_help()


if __name__ == "__main__":
    main()
