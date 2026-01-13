#!/usr/bin/env python3
"""
Test script for the /cluster_summary endpoint.
Tests the endpoint with real data and checks for common issues.
"""

import json
import requests
import sys
from pathlib import Path
from typing import Dict, Any
import time

# Default API URL
API_URL = "http://localhost:8000"
ENDPOINT = f"{API_URL}/cluster_summary"

def load_test_articles() -> list:
    """Load test articles from the test file."""
    test_file = Path(__file__).parent.parent.parent / "data" / "input" / "m2_articles_1_test.json"
    
    if not test_file.exists():
        print(f"❌ Test file not found: {test_file}")
        return []
    
    with open(test_file, 'r', encoding='utf-8') as f:
        articles = json.load(f)
    
    # Convert to the format expected by the API
    formatted_articles = []
    for article in articles:
        formatted_articles.append({
            "url": article.get("id", article.get("url", "")),
            "title": article.get("title", ""),
            "body": article.get("body", ""),
            "language": article.get("language", "en"),
            "published_at": article.get("published_at", ""),
        })
    
    return formatted_articles

def test_health_check():
    """Test if the API server is running."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ API server is running")
            return True
        else:
            print(f"⚠️  Health check returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to API at {API_URL}")
        print("   Make sure the server is running: ./start_server.sh")
        return False
    except Exception as e:
        print(f"❌ Error checking health: {e}")
        return False

def test_cluster_summary_endpoint(articles: list) -> Dict[str, Any]:
    """Test the /cluster_summary endpoint."""
    
    payload = {
        "request_id": f"test_{int(time.time())}",
        "filters_used": {},
        "articles": articles
    }
    
    print(f"\n📤 Sending request to {ENDPOINT}")
    print(f"   Articles: {len(articles)}")
    print(f"   Request ID: {payload['request_id']}")
    
    start_time = time.time()
    
    try:
        # Set a long timeout for processing
        response = requests.post(
            ENDPOINT,
            json=payload,
            timeout=600,  # 10 minutes timeout
            headers={
                "Content-Type": "application/json",
            }
        )
        
        elapsed_time = time.time() - start_time
        
        print(f"\n⏱️  Response received in {elapsed_time:.2f} seconds")
        print(f"   Status Code: {response.status_code}")
        
        # Check response headers
        print(f"\n📋 Response Headers:")
        print(f"   Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"   Connection: {response.headers.get('Connection', 'N/A')}")
        print(f"   Keep-Alive: {response.headers.get('Keep-Alive', 'N/A')}")
        print(f"   X-Process-Time: {response.headers.get('X-Process-Time', 'N/A')}")
        
        if response.status_code != 200:
            print(f"\n❌ Request failed with status {response.status_code}")
            print(f"   Response: {response.text[:500]}")
            return {"error": f"Status {response.status_code}", "response": response.text}
        
        # Parse response
        try:
            data = response.json()
        except json.JSONDecodeError as e:
            print(f"\n❌ Invalid JSON response: {e}")
            print(f"   Response: {response.text[:500]}")
            return {"error": "Invalid JSON", "response": response.text}
        
        # Validate response structure
        print(f"\n✅ Response Structure:")
        print(f"   Request ID: {data.get('request_id', 'N/A')}")
        print(f"   Summary Type: {data.get('summary_type', 'N/A')}")
        print(f"   Cluster Count: {data.get('cluster_count', 0)}")
        print(f"   Processed At: {data.get('processed_at', 'N/A')}")
        
        clusters = data.get('clusters', [])
        print(f"\n📊 Clusters ({len(clusters)}):")
        
        for i, cluster in enumerate(clusters, 1):
            print(f"\n   Cluster {i}:")
            print(f"      ID: {cluster.get('cluster_id', 'N/A')}")
            print(f"      Category: {cluster.get('category', 'N/A')}")
            print(f"      Subcategory: {cluster.get('subcategory', 'N/A')}")
            print(f"      Article Count: {cluster.get('article_count', 0)}")
            print(f"      Summary Length: {len(cluster.get('topic_summary', ''))} chars")
            
            keywords = cluster.get('keywords', {})
            if keywords:
                lda_kw = keywords.get('lda', [])
                tfidf_kw = keywords.get('tfidf', [])
                print(f"      LDA Keywords: {len(lda_kw)}")
                print(f"      TF-IDF Keywords: {len(tfidf_kw)}")
        
        return {
            "success": True,
            "status_code": response.status_code,
            "elapsed_time": elapsed_time,
            "data": data
        }
        
    except requests.exceptions.Timeout:
        elapsed_time = time.time() - start_time
        print(f"\n❌ Request timed out after {elapsed_time:.2f} seconds")
        print("   This might be a timeout issue n8n is experiencing")
        return {"error": "Timeout", "elapsed_time": elapsed_time}
    
    except requests.exceptions.ConnectionError as e:
        print(f"\n❌ Connection error: {e}")
        return {"error": "ConnectionError", "message": str(e)}
    
    except Exception as e:
        elapsed_time = time.time() - start_time
        print(f"\n❌ Unexpected error: {e}")
        print(f"   Type: {type(e).__name__}")
        return {"error": str(e), "elapsed_time": elapsed_time}

def main():
    """Main test function."""
    print("=" * 80)
    print("TESTING /cluster_summary ENDPOINT")
    print("=" * 80)
    
    # Test 1: Health check
    print("\n1️⃣  Testing API health...")
    if not test_health_check():
        sys.exit(1)
    
    # Test 2: Load test articles
    print("\n2️⃣  Loading test articles...")
    articles = load_test_articles()
    if not articles:
        print("❌ No test articles found")
        sys.exit(1)
    print(f"✅ Loaded {len(articles)} articles")
    
    # Test 3: Test endpoint
    print("\n3️⃣  Testing /cluster_summary endpoint...")
    result = test_cluster_summary_endpoint(articles)
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    
    if result.get("success"):
        print("✅ Endpoint test PASSED")
        print(f"   Response time: {result.get('elapsed_time', 0):.2f}s")
        print(f"   Clusters generated: {result.get('data', {}).get('cluster_count', 0)}")
    else:
        print("❌ Endpoint test FAILED")
        print(f"   Error: {result.get('error', 'Unknown')}")
        if result.get('elapsed_time'):
            print(f"   Time before failure: {result.get('elapsed_time'):.2f}s")
    
    print("\n💡 Common n8n Issues to Check:")
    print("   - Timeout settings (n8n default is often 60s)")
    print("   - Response size limits")
    print("   - Connection keep-alive settings")
    print("   - Content-Type headers")
    
    return 0 if result.get("success") else 1

if __name__ == "__main__":
    sys.exit(main())
