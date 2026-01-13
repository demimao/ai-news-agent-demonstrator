#!/usr/bin/env python3
"""
Verify that LDA keywords are actually being generated and returned.
"""

import json
import requests
from pathlib import Path

API_URL = "http://localhost:8000"
ENDPOINT = f"{API_URL}/cluster_summary"

def test_lda_generation():
    """Test LDA keyword generation with real data."""
    
    # Load test articles
    test_file = Path(__file__).parent.parent.parent / "data" / "input" / "m2_articles_1_test.json"
    with open(test_file, 'r') as f:
        articles_data = json.load(f)
    
    articles = [{
        "url": a.get("id", ""),
        "title": a.get("title", ""),
        "body": a.get("body", ""),
        "language": a.get("language", "en"),
        "published_at": a.get("published_at", ""),
    } for a in articles_data]
    
    payload = {
        "request_id": "lda_verify_test",
        "filters_used": {},
        "articles": articles
    }
    
    print("Testing LDA keyword generation...")
    print(f"Sending {len(articles)} articles to endpoint...\n")
    
    response = requests.post(ENDPOINT, json=payload, timeout=600)
    
    if response.status_code != 200:
        print(f"❌ Error: {response.status_code}")
        print(response.text)
        return
    
    data = response.json()
    clusters = data.get('clusters', [])
    
    print(f"✅ Response received: {len(clusters)} cluster(s)\n")
    print("=" * 80)
    
    for cluster in clusters:
        cluster_id = cluster.get('cluster_id')
        keywords = cluster.get('keywords', {})
        lda_kw = keywords.get('lda', [])
        tfidf_kw = keywords.get('tfidf', [])
        
        print(f"\nCluster {cluster_id}:")
        print(f"  Category: {cluster.get('category')}")
        print(f"  Subcategory: {cluster.get('subcategory')}")
        print(f"  Articles: {cluster.get('article_count')}")
        
        print(f"\n  📌 LDA Keywords ({len(lda_kw)}):")
        if lda_kw:
            for i, kw in enumerate(lda_kw, 1):
                print(f"     {i}. '{kw}' (type: {type(kw).__name__}, len: {len(kw)})")
                # Check for placeholder values
                if 'keyword' in kw.lower() or kw.lower() in ['kw1', 'kw2', 'kw3']:
                    print(f"        ⚠️  WARNING: This looks like a placeholder!")
        else:
            print("     ❌ NO LDA KEYWORDS GENERATED!")
        
        print(f"\n  📌 TF-IDF Keywords ({len(tfidf_kw)}):")
        if tfidf_kw:
            for i, kw in enumerate(tfidf_kw, 1):
                print(f"     {i}. '{kw}'")
        else:
            print("     ❌ NO TF-IDF KEYWORDS GENERATED!")
        
        print("\n" + "-" * 80)
    
    # Print full JSON for inspection
    print("\n\nFull Response JSON:")
    print(json.dumps(data, indent=2)[:2000])  # First 2000 chars

if __name__ == "__main__":
    test_lda_generation()
