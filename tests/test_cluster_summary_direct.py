#!/usr/bin/env python3
"""
Direct test script for cluster_summary endpoint.
Tests the function directly without needing a running server.
Shows all response fields in a readable format.
"""

import json
from pathlib import Path
from typing import Any, Dict

# Add src to path
import sys
sys.path.insert(0, str(Path(__file__).parent / "src"))

from api.endpoints.cluster_summary import cluster_summary_endpoint, ClusterSummaryRequest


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


def test_endpoint_direct():
    """Test the cluster_summary endpoint function directly."""
    print("=" * 80)
    print("Testing /cluster_summary endpoint (direct function call)")
    print("=" * 80)
    print()
    
    # Load test data
    test_file = Path("data/input/m2_articles_1_test.json")
    try:
        data = load_test_data(test_file)
        print(f"✓ Loaded {len(data['articles'])} articles from {test_file}")
        print()
    except Exception as e:
        print(f"✗ Error loading test data: {e}")
        return
    
    # Create request object
    try:
        request = ClusterSummaryRequest(**data)
        print(f"✓ Created request with {len(request.articles)} articles")
        print()
    except Exception as e:
        print(f"✗ Error creating request: {e}")
        return
    
    # Call endpoint function
    print("Calling cluster_summary_endpoint...")
    print("(This may take a while as it processes articles and calls LLaMA)")
    print()
    
    try:
        result = cluster_summary_endpoint(request)
        
        # Convert Pydantic model to dict for printing
        if hasattr(result, 'model_dump'):
            result_dict = result.model_dump()
        elif hasattr(result, 'dict'):
            result_dict = result.dict()
        else:
            result_dict = result
        
        print("=" * 80)
        print("RESPONSE STRUCTURE - All Fields:")
        print("=" * 80)
        print()
        print_response_structure(result_dict)
        print()
        print("=" * 80)
        print("DETAILED BREAKDOWN:")
        print("=" * 80)
        print()
        
        # Top-level fields
        print("Top-level Response Fields:")
        print(f"  - request_id: {result_dict.get('request_id')}")
        print(f"  - summary_type: {result_dict.get('summary_type')}")
        print(f"  - cluster_count: {result_dict.get('cluster_count')}")
        print(f"  - processed_at: {result_dict.get('processed_at')}")
        print()
        
        # Clusters
        clusters = result_dict.get('clusters', [])
        print(f"Clusters ({len(clusters)} total):")
        print()
        
        for i, cluster in enumerate(clusters, 1):
            print(f"  Cluster {i}:")
            print(f"    - cluster_id: {cluster.get('cluster_id')}")
            print(f"    - category: {cluster.get('category')}")
            print(f"    - subcategory: {cluster.get('subcategory')}")
            print(f"    - article_count: {cluster.get('article_count')}")
            topic_summary = cluster.get('topic_summary', '')
            if topic_summary:
                print(f"    - topic_summary: {topic_summary[:150]}...")
            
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
            json.dump(result_dict, f, indent=2, ensure_ascii=False)
        print(f"✓ Full response saved to: {output_file}")
        
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_endpoint_direct()
