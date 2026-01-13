#!/usr/bin/env python3
"""
Quick test to show LDA keywords output from cluster_summary endpoint.
"""

import json
import requests
import sys
from pathlib import Path

API_URL = "http://localhost:8000"
ENDPOINT = f"{API_URL}/cluster_summary"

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
    print("Testing LDA Keywords Output\n" + "=" * 60)
    
    articles = load_test_articles()
    payload = {
        "request_id": "lda_test",
        "filters_used": {},
        "articles": articles
    }
    
    print(f"Sending {len(articles)} articles to endpoint...")
    response = requests.post(ENDPOINT, json=payload, timeout=600)
    
    if response.status_code != 200:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return
    
    data = response.json()
    clusters = data.get('clusters', [])
    
    print(f"\n✅ Response received: {len(clusters)} cluster(s)\n")
    
    for i, cluster in enumerate(clusters, 1):
        print(f"Cluster {i} (ID: {cluster.get('cluster_id')}):")
        print(f"  Category: {cluster.get('category')}")
        print(f"  Subcategory: {cluster.get('subcategory')}")
        print(f"  Articles: {cluster.get('article_count')}")
        
        keywords = cluster.get('keywords', {})
        lda_kw = keywords.get('lda', [])
        tfidf_kw = keywords.get('tfidf', [])
        
        print(f"\n  📌 LDA Keywords ({len(lda_kw)}):")
        if lda_kw:
            for j, kw in enumerate(lda_kw, 1):
                print(f"     {j}. {kw}")
        else:
            print("     (none)")
        
        print(f"\n  📌 TF-IDF Keywords ({len(tfidf_kw)}):")
        if tfidf_kw:
            for j, kw in enumerate(tfidf_kw, 1):
                print(f"     {j}. {kw}")
        else:
            print("     (none)")
        
        print(f"\n  Summary: {cluster.get('topic_summary', '')[:150]}...")
        print()

if __name__ == "__main__":
    main()
