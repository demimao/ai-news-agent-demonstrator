#!/usr/bin/env python3
"""
Show the exact output format from /summarize_clustered endpoint.
"""

import json
import requests
from pathlib import Path

API_URL = "http://localhost:8000"
ENDPOINT = f"{API_URL}/summarize_clustered"

def load_test_articles():
    """Load test articles."""
    test_file = Path(__file__).parent.parent.parent / "data" / "input" / "m2_articles_1_test.json"
    with open(test_file, 'r', encoding='utf-8') as f:
        articles = json.load(f)
    
    return [{
        "url": a.get("id", ""),
        "title": a.get("title", ""),
        "body": a.get("body", ""),
        "language": a.get("language", "en"),
        "published_at": a.get("published_at", ""),
    } for a in articles]

def main():
    print("=" * 80)
    print("EXACT OUTPUT FORMAT FROM /summarize_clustered ENDPOINT")
    print("=" * 80)
    print()
    
    articles = load_test_articles()
    payload = {
        "request_id": "example_request_123",
        "articles": articles
    }
    
    print("📤 Request Payload:")
    print(json.dumps({
        "request_id": payload["request_id"],
        "articles_count": len(payload["articles"])
    }, indent=2))
    print()
    
    print("⏳ Calling endpoint...")
    response = requests.post(ENDPOINT, json=payload, timeout=600)
    
    if response.status_code != 200:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return
    
    data = response.json()
    
    print("✅ Response received!\n")
    print("=" * 80)
    print("EXACT JSON RESPONSE:")
    print("=" * 80)
    print()
    print(json.dumps(data, indent=2, ensure_ascii=False))
    print()
    print("=" * 80)
    print("FORMATTED BREAKDOWN:")
    print("=" * 80)
    print()
    
    print(f"📋 Top-level fields:")
    print(f"   request_id: {data.get('request_id')}")
    print(f"   summary_type: {data.get('summary_type')}")
    print(f"   cluster_count: {data.get('cluster_count')}")
    print(f"   processed_at: {data.get('processed_at')}")
    print()
    
    clusters = data.get('clusters', [])
    print(f"📊 Clusters ({len(clusters)}):")
    print()
    
    for i, cluster in enumerate(clusters, 1):
        print(f"   Cluster {i}:")
        print(f"   ┌─ cluster_id: {cluster.get('cluster_id')}")
        print(f"   ├─ category: {cluster.get('category')}")
        print(f"   ├─ topic_label: {cluster.get('topic_label')}")
        print(f"   ├─ summary: \"{cluster.get('summary', '')[:100]}...\"")
        print(f"   └─ article_count: {cluster.get('article_count')}")
        print()
    
    mega_summary = data.get('mega_summary', {})
    print(f"📄 Mega Summary:")
    print(f"   ┌─ summary: \"{mega_summary.get('summary', '')[:150]}...\"")
    print(f"   └─ word_count: {mega_summary.get('word_count', 0)}")
    print()

if __name__ == "__main__":
    main()
