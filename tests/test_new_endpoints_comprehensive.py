#!/usr/bin/env python3
"""
Comprehensive Test Script for New Endpoints
============================================

Tests all newly implemented endpoints:
- /cluster_incremental - Incremental clustering
- /cluster_maintenance - Maintenance operations
- /cluster_stats - Statistics
- /topic_label - Topic labeling
- /keywords - Keyword extraction
- /category_label - Category labeling

Usage:
    python tests/test_new_endpoints_comprehensive.py
    python tests/test_new_endpoints_comprehensive.py --save  # Save results to file

Results:
    - Results are displayed in the terminal/console
    - Use --save flag to save results to data/output/test_results_TIMESTAMP.txt
    - Scroll up in terminal to see all output sections

Requirements:
    - API server running on http://localhost:8000
    - Test data file: data/input/m2_articles_1_test.json
"""

import json
import requests
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:8000"
TEST_DATA_FILE = Path(__file__).parent.parent / "data" / "input" / "m2_articles_1_test.json"

# Colors for terminal output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    """Print a formatted header."""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(80)}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 80}{Colors.RESET}\n")

def print_success(text: str):
    """Print success message."""
    print(f"{Colors.GREEN}✅ {text}{Colors.RESET}")

def print_error(text: str):
    """Print error message."""
    print(f"{Colors.RED}❌ {text}{Colors.RESET}")

def print_warning(text: str):
    """Print warning message."""
    print(f"{Colors.YELLOW}⚠️  {text}{Colors.RESET}")

def print_info(text: str):
    """Print info message."""
    print(f"{Colors.BLUE}ℹ️  {text}{Colors.RESET}")

def check_api_health() -> bool:
    """Check if API server is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print_success("API server is running")
            return True
        else:
            print_error(f"Health check returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print_error(f"Cannot connect to API at {API_BASE_URL}")
        print_warning("Make sure the server is running: ./start_server.sh")
        return False
    except Exception as e:
        print_error(f"Error checking health: {e}")
        return False

def load_test_articles() -> List[Dict[str, Any]]:
    """Load test articles from JSON file."""
    if not TEST_DATA_FILE.exists():
        print_error(f"Test data file not found: {TEST_DATA_FILE}")
        return []
    
    with open(TEST_DATA_FILE, 'r', encoding='utf-8') as f:
        articles = json.load(f)
    
    # Ensure articles have 'id' field (not 'url')
    formatted_articles = []
    for article in articles:
        formatted_article = {
            "id": article.get("id", article.get("url", "")),
            "title": article.get("title", ""),
            "body": article.get("body", ""),
            "language": article.get("language", "en"),
        }
        if article.get("source"):
            formatted_article["source"] = article.get("source")
        if article.get("published_at"):
            formatted_article["published_at"] = article.get("published_at")
        
        formatted_articles.append(formatted_article)
    
    return formatted_articles

def test_topic_label_endpoint(cluster_summary: str, article_ids: List[str]) -> Optional[Dict[str, Any]]:
    """Test /topic_label endpoint."""
    print_info("Testing /topic_label endpoint...")
    
    payload = {
        "request_id": f"test_topic_label_{int(time.time())}",
        "summary": cluster_summary, 
        "article_ids": article_ids,
        "max_words": 10
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/topic_label",
            json=payload,
            timeout=120
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            topic_label = result.get('topic_label', 'N/A')
            print_success(f"Topic label: '{topic_label}' ({elapsed:.2f}s)")
            print(f"   Summary length: {result.get('summary_length', 0)} chars")
            print(f"   Max words: {result.get('max_words', 0)}")
            if result.get('article_ids'):
                print(f"   Article IDs: {len(result.get('article_ids', []))} articles")
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def test_keywords_endpoint(articles: List[Dict[str, Any]], article_ids: List[str]) -> Optional[Dict[str, Any]]:
    """Test /keywords endpoint."""
    print_info("Testing /keywords endpoint...")
    
    payload = {
        "request_id": f"test_keywords_{int(time.time())}",
        "articles": articles,
        "article_ids": article_ids,
        "num_topics": 3
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/keywords",
            json=payload,
            timeout=120
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            lda_keywords = result.get('lda_keywords', [])
            tfidf_keywords = result.get('tfidf_keywords', [])
            lda_topics = result.get('lda_topics', [])
            
            print_success(f"LDA keywords: {len(lda_keywords)}, TF-IDF keywords: {len(tfidf_keywords)} ({elapsed:.2f}s)")
            print(f"   LDA Keywords: {', '.join(lda_keywords[:10]) if lda_keywords else 'None'}")
            if lda_topics:
                print(f"   LDA Topics: {len(lda_topics)} topics found")
                for i, topic in enumerate(lda_topics[:3], 1):
                    topic_words = topic.get('words', [])
                    print(f"      Topic {i}: {', '.join(topic_words[:5]) if topic_words else 'None'}")
            print(f"   TF-IDF Keywords: {', '.join(tfidf_keywords[:10]) if tfidf_keywords else 'None'}")
            print(f"   Article count: {result.get('article_count', 0)}")
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def test_category_label_endpoint(
    cluster_summary: str,
    article_ids: List[str],
    article_count: int,
    cluster_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """Test /category_label endpoint."""
    print_info("Testing /category_label endpoint...")
    
    payload = {
        "request_id": f"test_category_label_{int(time.time())}",
        "summary": cluster_summary,  # Fixed: use 'summary' not 'cluster_summary'
        "article_ids": article_ids,
        "article_count": article_count,
        "cluster_id": cluster_id
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/category_label",
            json=payload,
            timeout=120
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            category = result.get('category', 'N/A')
            print_success(f"Category: '{category}' ({elapsed:.2f}s)")
            print(f"   Article count: {result.get('article_count', 0)}")
            print(f"   Summary length: {result.get('summary_length', 0)} chars")
            print(f"   Used LDA: {result.get('used_lda', False)}")
            print(f"   Is noise cluster: {result.get('is_noise_cluster', False)}")
            if result.get('cluster_id'):
                print(f"   Cluster ID: {result.get('cluster_id')}")
            if result.get('article_ids'):
                print(f"   Article IDs: {len(result.get('article_ids', []))} articles")
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def test_cluster_incremental_endpoint(articles: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Test /cluster_incremental endpoint."""
    print_info("Testing /cluster_incremental endpoint...")
    
    payload = {
        "request_id": f"test_incremental_{int(time.time())}",
        "articles": articles,
        "similarity_threshold": 0.7,
        "use_existing_clusters": False,  # Start fresh for testing
        "min_cluster_size": 2
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/cluster_incremental",
            json=payload,
            timeout=300  # 5 minutes for clustering
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            clusters = result.get('clusters', [])
            matched = result.get('matched_articles', 0)
            new_articles = result.get('new_articles', 0)
            total_existing = result.get('total_existing_clusters', 0)
            print_success(f"Clusters: {len(clusters)}, Matched: {matched}, New: {new_articles} ({elapsed:.2f}s)")
            print(f"   Total existing clusters: {total_existing}")
            print(f"   Total articles processed: {result.get('total_articles', 0)}")
            if clusters:
                print(f"   Cluster details:")
                for i, cluster in enumerate(clusters[:3], 1):  # Show first 3 clusters
                    cluster_id = cluster.get('cluster_id', 'N/A')
                    article_count = cluster.get('article_count', 0)
                    is_new = cluster.get('is_new', False)
                    matched_from = cluster.get('matched_from')
                    print(f"      Cluster {i}: ID={cluster_id}, Articles={article_count}, New={is_new}")
                    if matched_from:
                        print(f"         Matched from: {matched_from}")
                    article_ids = cluster.get('article_ids', [])
                    if article_ids:
                        print(f"         Article IDs: {', '.join(article_ids[:3])}{'...' if len(article_ids) > 3 else ''}")
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def test_cluster_stats_endpoint() -> Optional[Dict[str, Any]]:
    """Test /cluster_stats endpoint."""
    print_info("Testing /cluster_stats endpoint...")
    
    try:
        start_time = time.time()
        response = requests.get(
            f"{API_BASE_URL}/cluster_stats",
            params={"request_id": f"test_stats_{int(time.time())}"},
            timeout=30
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            total = result.get('total_clusters', 0)
            active = result.get('active_clusters', 0)
            archived = result.get('archived_clusters', 0)
            total_articles = result.get('total_articles', 0)
            avg_size = result.get('avg_cluster_size', 0)
            
            print_success(f"Total clusters: {total}, Active: {active}, Archived: {archived} ({elapsed:.2f}s)")
            print(f"   Total articles: {total_articles}")
            print(f"   Average cluster size: {avg_size:.2f}")
            
            # Show size distribution if available
            size_dist = result.get('size_distribution', [])
            if size_dist:
                print(f"   Size distribution:")
                for dist in size_dist[:5]:  # Show first 5 buckets
                    size_range = dist.get('size_range', 'N/A')
                    count = dist.get('count', 0)
                    total_arts = dist.get('total_articles', 0)
                    print(f"      {size_range}: {count} clusters ({total_arts} articles)")
            
            # Show category distribution if available
            cat_dist = result.get('category_distribution', [])
            if cat_dist:
                print(f"   Category distribution:")
                for cat in cat_dist[:5]:  # Show first 5 categories
                    category = cat.get('category', 'N/A')
                    cluster_count = cat.get('cluster_count', 0)
                    total_arts = cat.get('total_articles', 0)
                    print(f"      {category}: {cluster_count} clusters ({total_arts} articles)")
            
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def test_cluster_maintenance_endpoint() -> Optional[Dict[str, Any]]:
    """Test /cluster_maintenance endpoint."""
    print_info("Testing /cluster_maintenance endpoint...")
    
    payload = {
        "request_id": f"test_maintenance_{int(time.time())}",
        "operation": "all",
        "similarity_threshold": 0.85,
        "days_inactive": 30
    }
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{API_BASE_URL}/cluster_maintenance",
            json=payload,
            timeout=120
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            result = response.json()
            merges = len(result.get('merges', []))
            archived = result.get('archived', {}).get('total_archived', 0)
            print_success(f"Merges: {merges}, Archived: {archived} ({elapsed:.2f}s)")
            return result
        else:
            print_error(f"Status {response.status_code}: {response.text[:200]}")
            return None
    except Exception as e:
        print_error(f"Error: {e}")
        return None

def generate_cluster_summary(articles: List[Dict[str, Any]]) -> str:
    """Generate a summary from cluster articles by combining their text.
    
    Note: In production, you'd call the /summarize_clustered endpoint,
    but for testing we'll create a simple combined summary.
    """
    texts = []
    for article in articles:
        title = article.get('title', '')
        body = article.get('body', '')
        if title and body:
            texts.append(f"{title}. {body}")
        elif body:
            texts.append(body)
        elif title:
            texts.append(title)
    
    # Combine all article texts
    combined_text = " ".join(texts)
    
    # For testing, create a reasonable summary length
    # In production, use the summarization endpoint for better quality
    if len(combined_text) > 800:
        # Truncate but keep it meaningful
        return combined_text[:800] + "..."
    return combined_text


def test_full_workflow(articles: List[Dict[str, Any]]):
    """Test the full workflow: incremental clustering -> topic/keywords/category labeling."""
    print_header("FULL WORKFLOW TEST")
    
    # Step 1: Incremental Clustering
    print_info("Step 1: Running incremental clustering...")
    cluster_result = test_cluster_incremental_endpoint(articles)
    
    if not cluster_result:
        print_error("Incremental clustering failed. Cannot continue workflow test.")
        return
    
    clusters = cluster_result.get('clusters', [])
    if not clusters:
        print_warning("No clusters created. Cannot test labeling endpoints.")
        return
    
    # Use first cluster for labeling tests
    first_cluster = clusters[0]
    cluster_id = first_cluster.get('cluster_id')
    cluster_article_ids = first_cluster.get('article_ids', [])
    
    print_info(f"Using cluster {cluster_id} with {len(cluster_article_ids)} articles for labeling tests")
    
    # Get full articles for keywords endpoint and summary generation
    cluster_articles = [a for a in articles if a.get('id') in cluster_article_ids]
    
    if not cluster_articles:
        print_error("No articles found for cluster. Cannot continue.")
        return
    
    # Generate cluster summary from articles (since incremental endpoint doesn't return summaries)
    print_info("Generating cluster summary from articles...")
    cluster_summary = generate_cluster_summary(cluster_articles)
    
    if not cluster_summary or not cluster_summary.strip():
        print_error("Failed to generate cluster summary. Cannot test labeling endpoints.")
        return
    
    print_success(f"Generated summary ({len(cluster_summary)} chars)")
    
    # Step 2: Topic Labeling
    print_info("\nStep 2: Testing topic labeling...")
    topic_result = test_topic_label_endpoint(cluster_summary, cluster_article_ids)
    
    # Step 3: Keywords Extraction
    print_info("\nStep 3: Testing keyword extraction...")
    keywords_result = test_keywords_endpoint(cluster_articles, cluster_article_ids)
    
    # Step 4: Category Labeling
    print_info("\nStep 4: Testing category labeling...")
    category_result = test_category_label_endpoint(
        cluster_summary,
        cluster_article_ids,
        len(cluster_article_ids),
        cluster_id
    )
    
    # Summary with details
    print_header("WORKFLOW TEST SUMMARY")
    print(f"Clusters created: {len(clusters)}")
    print(f"Topic label: {'✅' if topic_result else '❌'}")
    if topic_result:
        print(f"   → Topic: '{topic_result.get('topic_label', 'N/A')}'")
    print(f"Keywords: {'✅' if keywords_result else '❌'}")
    if keywords_result:
        lda_kw = keywords_result.get('lda_keywords', [])
        tfidf_kw = keywords_result.get('tfidf_keywords', [])
        print(f"   → LDA: {', '.join(lda_kw[:5]) if lda_kw else 'None'}")
        print(f"   → TF-IDF: {', '.join(tfidf_kw[:5]) if tfidf_kw else 'None'}")
    print(f"Category label: {'✅' if category_result else '❌'}")
    if category_result:
        print(f"   → Category: '{category_result.get('category', 'N/A')}'")

def main():
    """Main test function."""
    import sys
    
    # Check if output should be saved to file
    save_to_file = "--save" in sys.argv or "-s" in sys.argv
    output_file = None
    
    if save_to_file:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = Path(__file__).parent.parent / "data" / "output" / f"test_results_{timestamp}.txt"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        print(f"Saving results to: {output_file}")
    
    # Redirect output if saving to file
    original_print = print
    output_lines = []
    
    def capture_print(*args, **kwargs):
        """Capture print output."""
        line = " ".join(str(arg) for arg in args)
        output_lines.append(line)
        original_print(*args, **kwargs)
    
    if save_to_file:
        import builtins
        builtins.print = capture_print
    
    try:
        print_header("COMPREHENSIVE ENDPOINT TEST SUITE")
        print(f"API Base URL: {API_BASE_URL}")
        print(f"Test Data: {TEST_DATA_FILE}")
        print(f"Timestamp: {datetime.now().isoformat()}")
        
        # Check API health
        print_header("API HEALTH CHECK")
        if not check_api_health():
            print_error("API server is not available. Exiting.")
            return 1
        
        # Load test articles
        print_header("LOADING TEST DATA")
        articles = load_test_articles()
        if not articles:
            print_error("No test articles loaded. Exiting.")
            return 1
        
        print_success(f"Loaded {len(articles)} articles")
        for i, article in enumerate(articles[:3], 1):  # Show first 3
            print(f"  {i}. {article.get('title', 'No title')[:60]}...")
        
        # Test individual endpoints
        print_header("INDIVIDUAL ENDPOINT TESTS")
        
        # Test cluster_stats (should work even with no clusters)
        stats_result = test_cluster_stats_endpoint()
        
        # Test cluster_maintenance (may not do much if no clusters exist)
        maintenance_result = test_cluster_maintenance_endpoint()
        
        # Test full workflow (clustering + labeling)
        test_full_workflow(articles)
        
        # Final summary
        print_header("FINAL SUMMARY")
        print(f"Test completed at: {datetime.now().isoformat()}")
        print(f"Articles tested: {len(articles)}")
        print(f"Stats endpoint: {'✅' if stats_result else '❌'}")
        print(f"Maintenance endpoint: {'✅' if maintenance_result else '❌'}")
        
        print("\n" + Colors.BOLD + "All tests completed!" + Colors.RESET)
        print_warning("Review the output above for any failures.")
        
        # Save to file if requested
        if save_to_file and output_lines and output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                # Remove ANSI color codes for file output
                for line in output_lines:
                    clean_line = line
                    for code in [Colors.GREEN, Colors.RED, Colors.YELLOW, Colors.BLUE, Colors.RESET, Colors.BOLD]:
                        clean_line = clean_line.replace(code, '')
                    f.write(clean_line + '\n')
            print(f"\n✅ Results saved to: {output_file}")
        
        return 0
    finally:
        # Restore original print
        if save_to_file:
            import builtins
            builtins.print = original_print

if __name__ == "__main__":
    exit(main())
