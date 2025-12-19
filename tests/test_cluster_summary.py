#!/usr/bin/env python3
"""
Test script for cluster_summary endpoint.
Shows all response fields in a readable format.
"""

import json
import requests
from pathlib import Path
from typing import Any, Dict

# Configuration
API_URL = "http://localhost:8000/cluster_summary"  # Adjust if your API runs on a different port
TEST_DATA_FILE = Path("data/input/m2_articles_1_test.json")


def load_test_data(file_path: Path) -> Dict[str, Any]:
    """Load test articles from JSON file."""
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Handle different JSON structures
    if isinstance(data, dict) and "articles" in data:
        articles = data["articles"]
    elif isinstance(data, list):
        articles = data
    else:
        raise ValueError(f"Unexpected data format in {file_path}")
    
    return {
        "request_id": "test_cluster_summary_001",
        "filters_used": {},
        "articles": articles
    }


def print_response_structure(response_data: Dict[str, Any], indent: int = 0) -> None:
    """Recursively print the response structure showing all fields."""
    prefix = "  " * indent
    
    if isinstance(response_data, dict):
        for key, value in response_data.items():
            if isinstance(value, (dict, list)):
                print(f"{prefix}{key}:")
                print_response_structure(value, indent + 1)
            else:
                # Truncate long strings for readability
                if isinstance(value, str) and len(value) > 100:
                    print(f"{prefix}{key}: {value[:100]}... (length: {len(value)})")
                else:
                    print(f"{prefix}{key}: {value}")
    elif isinstance(response_data, list):
        print(f"{prefix}[List with {len(response_data)} items]")
        if response_data:
            # Show structure of first item
            print(f"{prefix}  First item structure:")
            print_response_structure(response_data[0], indent + 2)
            if len(response_data) > 1:
                print(f"{prefix}  ... ({len(response_data) - 1} more items)")
    else:
        if isinstance(response_data, str) and len(response_data) > 100:
            print(f"{prefix}{response_data[:100]}... (length: {len(response_data)})")
        else:
            print(f"{prefix}{response_data}")


def test_endpoint():
    """Test the cluster_summary endpoint and display all fields."""
    print("=" * 80)
    print("Testing /cluster_summary endpoint")
    print("=" * 80)
    print()
    
    # Load test data
    try:
        payload = load_test_data(TEST_DATA_FILE)
        print(f"✓ Loaded {len(payload['articles'])} articles from {TEST_DATA_FILE}")
        print()
    except Exception as e:
        print(f"✗ Error loading test data: {e}")
        return
    
    # Make API request
    print(f"Making POST request to {API_URL}...")
    print()
    
    try:
        response = requests.post(API_URL, json=payload, timeout=300)
        response.raise_for_status()
        
        result = response.json()
        
        print("=" * 80)
        print("RESPONSE STRUCTURE - All Fields:")
        print("=" * 80)
        print()
        print_response_structure(result)
        print()
        print("=" * 80)
        print("DETAILED BREAKDOWN:")
        print("=" * 80)
        print()
        
        # Top-level fields
        print("Top-level Response Fields:")
        print(f"  - request_id: {result.get('request_id')}")
        print(f"  - summary_type: {result.get('summary_type')}")
        print(f"  - cluster_count: {result.get('cluster_count')}")
        print(f"  - processed_at: {result.get('processed_at')}")
        print()
        
        # Clusters
        clusters = result.get('clusters', [])
        print(f"Clusters ({len(clusters)} total):")
        print()
        
        for i, cluster in enumerate(clusters, 1):
            print(f"  Cluster {i}:")
            print(f"    - cluster_id: {cluster.get('cluster_id')}")
            print(f"    - category: {cluster.get('category')}")
            print(f"    - subcategory: {cluster.get('subcategory')}")
            print(f"    - article_count: {cluster.get('article_count')}")
            print(f"    - topic_summary: {cluster.get('topic_summary', '')[:150]}...")
            
            # Keywords
            keywords = cluster.get('keywords', {})
            if keywords:
                print(f"    - keywords:")
                if 'lda' in keywords:
                    print(f"        - lda: {keywords['lda']}")
                if 'tfidf' in keywords:
                    print(f"        - tfidf: {keywords['tfidf']}")
            
            # Articles
            articles = cluster.get('articles', [])
            print(f"    - articles ({len(articles)} articles):")
            for j, article in enumerate(articles[:3], 1):  # Show first 3
                print(f"        Article {j}:")
                print(f"          - id: {article.get('id')}")
                print(f"          - title: {article.get('title', '')[:60]}...")
                print(f"          - body: {article.get('body', '')[:60]}...")
                print(f"          - language: {article.get('language')}")
                print(f"          - source: {article.get('source')}")
                print(f"          - published_at: {article.get('published_at')}")
            if len(articles) > 3:
                print(f"        ... ({len(articles) - 3} more articles)")
            print()
        
        # Save full response to file
        output_file = Path("data/output/cluster_summary_test_response.json")
        output_file.parent.mkdir(parents=True, exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"✓ Full response saved to: {output_file}")
        
    except requests.exceptions.ConnectionError:
        print("✗ Error: Could not connect to API. Is the server running?")
        print(f"   Expected URL: {API_URL}")
        print()
        print("To start the server, run:")
        print("   uvicorn api.main:app --reload")
    except requests.exceptions.HTTPError as e:
        print(f"✗ HTTP Error: {e}")
        print(f"   Response: {response.text}")
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_endpoint()
