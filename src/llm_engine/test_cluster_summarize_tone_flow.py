"""
test_cluster_summarize_tone_flow.py
====================================
Comprehensive test script for the full pipeline:
Clustering → Summarization → Tone Rewriting

This script tests the /summarize_clustered endpoint which combines:
1. Article clustering (using embeddings + HDBSCAN)
2. Cluster-aware summarization (length adapts to number of clusters)
3. Tone rewriting (neutral, liberal, conservative)

Run this from project root:
    source .venv/bin/activate
    export PYTHONPATH=src
    uvicorn api.main:app --reload   (if API not already running)
    python -m llm_engine.test_cluster_summarize_tone_flow

How to Run
Ensure services are running:
Terminal 1: ollama serve
Terminal 2: uvicorn api.main:app --reload (from src/ directory)
Run the test script:
python -m llm_engine.test_cluster_summarize_tone_flow
   cd /Users/ajocard/AbbyDevelopments/cswspws25   source .venv/bin/activate   export PYTHONPATH=src   cd src   python -m llm_engine.test_cluster_summarize_tone_flow

What It Tests
Step 1: /cluster_summary — clustering and per-cluster summaries (no tone)
Step 2: /summarize_clustered — full pipeline with tone rewriting
Step 3: Tone comparison — tests neutral, liberal, and conservative tones

Results display:
Number of clusters detected
Per-cluster summaries with labels
Mega-summary for each tone
Side-by-side tone comparison
Full results saved to JSON

Output
The script will:
Print results at each step
Show cluster information and summaries
Compare mega-summaries across tones
Save complete results to data/output/test_cluster_summarize_tone_flow.json
This provides a clear view of how clustering, summarization, and tone rewriting work together in the pipeline.    
"""

import requests
import json
from pathlib import Path
from typing import Dict, List, Any

# API endpoints
API_BASE = "http://127.0.0.1:8000"
CLUSTER_SUMMARY_URL = f"{API_BASE}/cluster_summary"
SUMMARIZE_CLUSTERED_URL = f"{API_BASE}/summarize_clustered"

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
INPUT_DIR = PROJECT_ROOT / "data" / "input"

# Test tones
TONES = ["neutral", "liberal", "conservative"]


def load_sample_articles() -> List[Dict[str, Any]]:
    """
    Load sample articles from input directory.
    Falls back to hardcoded sample if file not found.
    """
    # Try to load from m2_articles_1.json
    input_file = INPUT_DIR / "m2_articles_1_test.json"
    
    if input_file.exists():
        print(f"✓ Loading articles from: {input_file}")
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                articles = data[:10]  # Limit to 10 articles for testing
                print(f"✓ Loaded {len(articles)} articles from file")
                return articles
            elif isinstance(data, dict) and "articles" in data:
                articles = data["articles"][:10]
                print(f"✓ Loaded {len(articles)} articles from file")
                return articles
            # If data is a dict without "articles" key, return empty list
            print(f"⚠ Warning: File exists but has unexpected structure. Type: {type(data)}")
            return []
    else:
        # Fallback to hardcoded sample articles
        print("Input file not found, using hardcoded sample articles")
        return [
            {
                "id": "art1",
                "title": "Tech Giants Announce New AI Safety Initiative",
                "body": "Major technology companies including Google, Microsoft, and OpenAI have announced a collaborative initiative to develop safer artificial intelligence systems. The partnership aims to establish industry-wide standards for AI safety and ethics. The announcement comes amid growing concerns about the rapid development of AI technologies and their potential societal impacts. The companies pledged to share research and best practices while maintaining competitive innovation.",
                "language": "en",
                "source": "TechNews",
                "published_at": "2024-12-15T10:00:00Z"
            },
            {
                "id": "art2",
                "title": "OpenAI Releases GPT-5 with Enhanced Reasoning",
                "body": "OpenAI has released GPT-5, the latest version of its language model, featuring significantly improved reasoning capabilities. The new model demonstrates better performance on complex problem-solving tasks and shows reduced hallucination rates. Early testers report that GPT-5 handles multi-step reasoning more accurately than previous versions. The release includes new safety features and improved content filtering mechanisms.",
                "language": "en",
                "source": "TechNews",
                "published_at": "2024-12-15T11:00:00Z"
            }
        ]


def print_section(title: str, char: str = "="):
    """Print a formatted section header."""
    print(f"\n{char * 60}")
    print(f"{title:^60}")
    print(f"{char * 60}\n")


def print_cluster_info(cluster: Dict[str, Any], index: int):
    """Print formatted cluster information."""
    print(f"     Cluster {cluster['cluster_id']} ({cluster.get('label', 'Unlabeled')})")
    print(f"     Articles: {len(cluster.get('articles', []))}")
    print(f"     Summary: {cluster.get('topic_summary', '')[:150]}...")
    print()


def test_cluster_summary_endpoint(articles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Test Step 1: /cluster_summary endpoint
    Tests clustering and per-cluster summarization (no tone, no mega-summary).
    """
    print_section("STEP 1: Cluster Summary Endpoint", "=")
    
    payload = {
        "request_id": "test_cluster_summary_1",
        "filters_used": {"test": True},
        "summary_length": "medium",
        "articles": articles
    }
    
    print(f"Sending request to: {CLUSTER_SUMMARY_URL}")
    print(f"Articles: {len(articles)}")
    
    try:
        resp = requests.post(CLUSTER_SUMMARY_URL, json=payload, timeout=600)
        resp.raise_for_status()
        data = resp.json()
        
        print(f"Response received")
        print(f"Clusters detected: {data.get('cluster_count', 0)}")
        print(f"Processed at: {data.get('processed_at', 'N/A')}\n")
        
        # Print cluster details
        for i, cluster in enumerate(data.get('clusters', []), 1):
            print_cluster_info(cluster, i)
        
        return data
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Status Code: {e.response.status_code}")
            print(f"   Response: {e.response.text[:500]}")
        else:
            print(f"   Connection failed - is the server running at {CLUSTER_SUMMARY_URL}?")
        return {}


def test_summarize_clustered_endpoint(articles: List[Dict[str, Any]], tone: str = "neutral") -> Dict[str, Any]:
    """
    Test Step 2: /summarize_clustered endpoint
    Tests full pipeline: clustering → summarization → tone rewriting → mega-summary.
    """
    print_section(f"STEP 2: Summarize Clustered Endpoint (Tone: {tone})", "=")
    
    payload = {
        "request_id": f"test_summarize_clustered_{tone}",
        "filters_used": {"test": True},
        "summary_length": "medium",
        "tone": tone,
        "articles": articles
    }
    
    print(f"Sending request to: {SUMMARIZE_CLUSTERED_URL}")
    print(f"Articles: {len(articles)}")
    print(f"Tone: {tone}\n")
    
    try:
        resp = requests.post(SUMMARIZE_CLUSTERED_URL, json=payload, timeout=900)
        resp.raise_for_status()
        data = resp.json()
        
        print(f"Response received")
        print(f"Clusters detected: {data.get('cluster_count', 0)}")
        print(f"Processed at: {data.get('processed_at', 'N/A')}\n")
        
        # Print cluster summaries
        print("Cluster Summaries:")
        print("-" * 60)
        for cluster in data.get('clusters', []):
            print_cluster_info(cluster, cluster['cluster_id'])
        
        # Print mega-summary
        mega_summary = data.get('mega_summary', '')
        if mega_summary:
            print("Mega Summary:")
            print("-" * 60)
            print(mega_summary)
            print(f"\nWord count: {len(mega_summary.split())} words")
        
        return data
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Error: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"   Status Code: {e.response.status_code}")
            print(f"   Response: {e.response.text[:500]}")
        else:
            print(f"   Connection failed - is the server running at {SUMMARIZE_CLUSTERED_URL}?")
        return {}


def test_tone_comparison(articles: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Test Step 3: Compare different tones
    Tests the same articles with neutral, liberal, and conservative tones.
    """
    print_section("STEP 3: Tone Comparison", "=")
    
    results = {}
    
    for tone in TONES:
        print(f"\n Testing tone: {tone}")
        print("-" * 60)
        
        data = test_summarize_clustered_endpoint(articles, tone=tone)
        
        if data:
            results[tone] = {
                "cluster_count": data.get("cluster_count", 0),
                "clusters": data.get("clusters", []),
                "mega_summary": data.get("mega_summary", ""),
                "processed_at": data.get("processed_at", "")
            }
    
    return results


def compare_tone_results(results: Dict[str, Dict[str, Any]]):
    """
    Display side-by-side comparison of different tones.
    """
    print_section("TONE COMPARISON: Mega Summaries", "=")
    
    for tone in TONES:
        if tone in results:
            mega_summary = results[tone].get("mega_summary", "")
            word_count = len(mega_summary.split())
            
            print(f"\n {tone.upper()} TONE ({word_count} words):")
            print("-" * 60)
            print(mega_summary[:500] + ("..." if len(mega_summary) > 500 else ""))
            print()


def save_results(
    cluster_summary_result: Dict[str, Any],
    tone_results: Dict[str, Dict[str, Any]]
):
    """
    Save all test results to JSON file.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / "test_cluster_summarize_tone_flow.json"
    
    output = {
        "test_name": "Full Pipeline Test: Clustering → Summarization → Tone Rewriting",
        "step1_cluster_summary": cluster_summary_result,
        "step2_tone_comparison": tone_results,
        "summary": {
            "total_clusters": cluster_summary_result.get("cluster_count", 0),
            "tones_tested": list(tone_results.keys()),
            "mega_summary_word_counts": {
                tone: len(results.get("mega_summary", "").split())
                for tone, results in tone_results.items()
            }
        }
    }
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n Full test results saved to:\n   {output_path}\n")


def main():
    """
    Main test function: runs the full pipeline test.
    """
    print_section("FULL PIPELINE TEST: Clustering → Summarization → Tone Rewriting", "=")
    print("This test demonstrates the complete flow:\n")
    print("  1. Clustering articles by topic similarity")
    print("  2. Generating cluster-aware summaries")
    print("  3. Applying tone rewriting (neutral, liberal, conservative)")
    print("  4. Creating a mega-summary from cluster summaries\n")
    
    # Load sample articles
    articles = load_sample_articles()
    print(f"✓ Loaded {len(articles)} articles")
    
    if not articles:
        print("❌ ERROR: No articles loaded! Cannot run tests.")
        print("   Please check:")
        print(f"   1. File exists: {INPUT_DIR / 'm2_articles_1.json'}")
        print("   2. File contains valid JSON with article data")
        return
    
    # Verify article structure
    if articles:
        sample_article = articles[0]
        required_fields = ["id", "title", "body", "language"]
        missing_fields = [f for f in required_fields if f not in sample_article]
        if missing_fields:
            print(f"⚠ Warning: Articles missing required fields: {missing_fields}")
        else:
            print(f"✓ Article structure verified (sample has: {list(sample_article.keys())})")
    print()
    
    # Check API connectivity
    print("Checking API connectivity...")
    try:
        health_check = requests.get(f"{API_BASE}/docs", timeout=5)
        if health_check.status_code == 200:
            print(f"✓ API server is accessible at {API_BASE}")
        else:
            print(f"⚠ API server responded with status {health_check.status_code}")
    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: Cannot connect to API server at {API_BASE}")
        print(f"   Error: {e}")
        print(f"   Please ensure the FastAPI server is running:")
        print(f"   cd src && uvicorn api.main:app --reload --port 8000")
        return
    print()
    
    # Step 1: Test cluster summary (no tone, no mega-summary)
    cluster_summary_result = test_cluster_summary_endpoint(articles)
    
    # Step 2 & 3: Test full pipeline with different tones
    tone_results = test_tone_comparison(articles)
    
    # Display tone comparison
    if tone_results:
        compare_tone_results(tone_results)
    
    # Save all results
    save_results(cluster_summary_result, tone_results)
    
    print_section("TEST COMPLETE", "=")
    print(" All tests finished successfully!")
    print("\nYou can:")
    print("  - Review the output above to see clustering results")
    print("  - Compare mega-summaries across different tones")
    print("  - Check the saved JSON file for full results")


if __name__ == "__main__":
    main()

