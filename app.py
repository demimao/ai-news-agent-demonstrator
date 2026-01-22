import streamlit as st
import requests
import json
import sys
import os
from requests.auth import HTTPBasicAuth


# CONFIGURATION
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook/cluster-summary")

# OpenSearch configuration
OPENSEARCH_URLS = [
    "https://opensearch:9200",
    "https://host.docker.internal:9200",
    "https://localhost:9200"
]
OPENSEARCH_USER = os.getenv("OPENSEARCH_USER", "admin")
OPENSEARCH_PASS = os.getenv("OPENSEARCH_PASS", "admin")

# Fallback categories if OpenSearch is unavailable
FALLBACK_CATEGORIES = [
    "Technology",
    "Global Politics",
    "Economy",
    "Sports",
    "Health"
]


@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_categories_from_opensearch():
    """Fetch unique categories from news_cluster_summaries index"""
    
    errors = []
    
    for base_url in OPENSEARCH_URLS:
        try:
            query = {
                "size": 0,
                "aggs": {
                    "unique_categories": {
                        "terms": {
                            "field": "category.keyword",
                            "size": 100
                        }
                    }
                }
            }
            
            url = f"{base_url}/news_cluster_summaries/_search"
            print(f"[DEBUG] Trying URL: {url}", file=sys.stderr)
            
            response = requests.post(
                url,
                json=query,
                auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
                verify=False,
                timeout=5
            )
            
            print(f"[DEBUG] Response status: {response.status_code}", file=sys.stderr)
            
            if response.status_code == 200:
                data = response.json()
                buckets = data.get("aggregations", {}).get("unique_categories", {}).get("buckets", [])
                categories = [bucket["key"] for bucket in buckets if bucket["key"]]
                
                if categories:
                    print(f"[DEBUG] Successfully loaded {len(categories)} categories from {base_url}", file=sys.stderr)
                    return sorted(categories), base_url, None
                    
        except Exception as e:
            print(f"[ERROR] {base_url}: {str(e)}", file=sys.stderr)
            continue
    
    print("[WARNING] All OpenSearch URLs failed, using fallback categories", file=sys.stderr)
    return FALLBACK_CATEGORIES, None, errors


@st.cache_data(ttl=300)
def fetch_subcategories_from_opensearch(category, opensearch_url):
    """Fetch subcategories for a given category"""
    
    if not opensearch_url:
        return []
    
    try:
        query = {
            "size": 0,
            "query": {
                "bool": {
                    "must": [{"term": {"category.keyword": category}}]
                }
            },
            "aggs": {
                "unique_subcategories": {
                    "terms": {
                        "field": "subcategory.keyword",
                        "size": 100
                    }
                }
            }
        }
        
        url = f"{opensearch_url}/news_cluster_summaries/_search"
        response = requests.post(
            url,
            json=query,
            auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
            verify=False,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            buckets = data.get("aggregations", {}).get("unique_subcategories", {}).get("buckets", [])
            subcategories = [bucket["key"] for bucket in buckets if bucket["key"] and bucket["key"].strip()]
            return sorted(subcategories)
            
    except Exception as e:
        print(f"[ERROR] Subcategory fetch error: {str(e)}", file=sys.stderr)
    
    return []


@st.cache_data(ttl=300)
def fetch_clusters_from_opensearch(category, subcategory, opensearch_url):
    """Fetch clusters for a given category (and optionally subcategory)"""
    
    if not opensearch_url:
        return [], None
    
    try:
        # Build query
        must_conditions = [{"term": {"category.keyword": category}}]
        
        if subcategory:
            must_conditions.append({"term": {"subcategory.keyword": subcategory}})
        
        query = {
            "size": 100,
            "query": {
                "bool": {
                    "must": must_conditions
                }
            },
            "sort": [
                {"processed_at": {"order": "desc"}}
            ]
        }
        
        url = f"{opensearch_url}/news_cluster_summaries/_search"
        response = requests.post(
            url,
            json=query,
            auth=HTTPBasicAuth(OPENSEARCH_USER, OPENSEARCH_PASS),
            verify=False,
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            hits = data.get("hits", {}).get("hits", [])
            clusters = []
            mega_summary = None
            
            for hit in hits:
                source = hit["_source"]
                
                # Get mega_summary from first cluster (they all have the same one)
                if mega_summary is None:
                    mega_summary = source.get("mega_summary", "")
                
                clusters.append({
                    "cluster_id": source.get("cluster_id"),
                    "id": source.get("id"),
                    "request_id": source.get("request_id"),
                    "topic_summary": source.get("topic_summary", ""),
                    "topic_label": source.get("topic_label", ""),
                    "articles": source.get("articles", []),
                    "article_count": source.get("article_count", 0),
                    "processed_at": source.get("processed_at", "")
                })
            
            return clusters, mega_summary
            
    except Exception as e:
        print(f"[ERROR] Cluster fetch error: {str(e)}", file=sys.stderr)
    
    return [], None


# UI LAYOUT
st.set_page_config(page_title="News Cluster Dashboard", layout="wide")
st.title("News Clustering Dashboard")

# Fetch categories from OpenSearch
with st.spinner("Loading categories..."):
    categories, opensearch_url, errors = fetch_categories_from_opensearch()

if opensearch_url:
    print(f"[INFO] Successfully connected to OpenSearch at {opensearch_url}", file=sys.stderr)
else:
    print("[WARNING] Using fallback categories", file=sys.stderr)

# Sidebar for inputs
with st.sidebar:
    st.header("Search Settings")
    
    # Category selection
    selected_category = st.selectbox("Select Category", options=categories)
    
    # Subcategory selection (dynamic based on category)
    subcategories = fetch_subcategories_from_opensearch(selected_category, opensearch_url) if opensearch_url else []
    selected_subcategory = None
    if subcategories:
        selected_subcategory = st.selectbox("Select Subcategory (Optional)", options=["All"] + subcategories)
        if selected_subcategory == "All":
            selected_subcategory = None
    
    # Keywords input
    keywords_str = st.text_input("Keywords (comma separated, optional)", value="")
    
    # Time window - Updated options
    time_window = st.selectbox(
        "Time Window",
        options=["last_6_hours", "last_12_hours", "last_24_hours", "last_3_days", "last_7_days"],
        index=2  # Default to last_24_hours
    )
    
    # Fixed advanced options - Updated max articles to 15
    style_version = "Neutral"
    sentiment_target = "None"
    size = 15  # Changed from 50 to 15
    
    st.caption(f"Using defaults: Style={style_version}, Sentiment={sentiment_target}, Max Articles={size}")
    
    run_btn = st.button("Generate Summary", type="primary")


# NEW: Browse clusters view (when subcategory is not available or empty)
if opensearch_url and not run_btn:
    st.markdown("---")
    st.subheader(f"Browse Clusters: {selected_category}")
    
    # Fetch clusters for the selected category
    with st.spinner("Loading clusters..."):
        clusters, mega_summary = fetch_clusters_from_opensearch(selected_category, selected_subcategory, opensearch_url)
    
    if clusters:
        st.info(f"Found {len(clusters)} clusters in this category")
        
        # Display mega summary if available
        if mega_summary:
            with st.expander("📰 Overall Summary (Mega Summary)", expanded=True):
                st.markdown("**Global overview of all clusters in this category:**")
                st.markdown(mega_summary)
                st.caption(f"Based on {len(clusters)} clusters")
        
        st.markdown("---")
        
        # Group clusters by request_id to show related clusters together
        clusters_by_request = {}
        for cluster in clusters:
            request_id = cluster.get("request_id", "unknown")
            if request_id not in clusters_by_request:
                clusters_by_request[request_id] = []
            clusters_by_request[request_id].append(cluster)
        
        # Display clusters grouped by request
        for request_id, request_clusters in clusters_by_request.items():
            if len(clusters_by_request) > 1:
                st.caption(f"{len(request_clusters)} clusters in this request")
            
            for cluster in request_clusters:
                cluster_id = cluster.get("cluster_id", "N/A")
                topic_label = cluster.get("topic_label", "")
                topic_summary = cluster.get("topic_summary", "")
                article_count = cluster.get("article_count", 0)
                processed_at = cluster.get("processed_at", "")[:19]  # Trim to datetime
                
                # Cluster header
                header_text = f"**Cluster {cluster_id}**"
                if topic_label:
                    header_text += f" - {topic_label}"
                header_text += f" ({article_count} articles)"
                
                with st.expander(header_text):
                    # Show topic summary
                    if topic_summary:
                        st.markdown("**Topic Summary:**")
                        st.markdown(topic_summary)
                        st.markdown("---")
                    
                    # Show metadata
                    st.caption(f"Processed: {processed_at}")
                    
                    # Show articles
                    articles = cluster.get("articles", [])
                    if articles:
                        st.markdown("**Articles in this cluster:**")
                        for i, article in enumerate(articles, 1):
                            article_id = article.get("id", "N/A")
                            title = article.get("title", "No title")
                            url = article.get("url", "")
                            
                            st.markdown(f"{i}. **{title}**")
                            st.caption(f"ID: {article_id}")
                            
                            if url and url.startswith("http"):
                                st.caption(f"[Link]({url})")
                            
                            st.markdown("")
                    else:
                        st.caption("No articles found in this cluster")
            
            if len(clusters_by_request) > 1:
                st.markdown("---")
    else:
        st.warning("No clusters found for this category. Try a different category or generate a new summary.")


if run_btn:
    print(f"[INFO] User requested summary for category: '{selected_category}'", file=sys.stderr)
    st.info(f"Generating summary for category: '{selected_category}'...")
    
    try:
        payload = {
            "time_window": time_window,
            "category": selected_category,
            "subcategory": selected_subcategory,
            "keywords": [k.strip() for k in keywords_str.split(",") if k.strip()],
            "size": size,
            "style_version": style_version,
            "sentiment_target": sentiment_target,
            "use_cluster_filter": True
        }
        
        print(f"[DEBUG] Request payload: {json.dumps(payload, indent=2)}", file=sys.stderr)
        
        # Send Request
        print(f"[INFO] Sending request to n8n", file=sys.stderr)
        with st.spinner("Processing... This may take up to 15 minutes"):
            response = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=900)
        
        print(f"[DEBUG] n8n response status: {response.status_code}", file=sys.stderr)
        
        if response.status_code == 200:
            data = response.json()
            print(f"[INFO] Received successful response from n8n", file=sys.stderr)
            
            # Check if no results found
            if data.get("batches_processed", 0) == 0 or data.get("source_clusters", 0) == 0:
                print(f"[WARNING] No results found: {data.get('message', 'N/A')}", file=sys.stderr)
                st.warning(f"{data.get('message', 'No articles found matching your filters')}")
                st.info("Try adjusting your filters or selecting a different category.")
            else:
                # Display Summary
                summary_text = data.get("final_summary", data.get("summary", ""))
                print(f"[INFO] Summary generated successfully. Length: {len(summary_text)} chars", file=sys.stderr)
                st.success("Analysis Complete!")
                
                # Show metadata
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Batches Processed", data.get("batches_processed", 0))
                with col2:
                    st.metric("Source Clusters", data.get("source_clusters", 0))
                with col3:
                    st.metric("Category", selected_category)
                
                # Display summary
                st.markdown("### Cluster Summary")
                st.markdown(summary_text)
                
                # Article titles button
                all_clusters = data.get("all_clusters", [])
                if all_clusters:
                    with st.expander("View Source Articles"):
                        for i, cluster in enumerate(all_clusters, 1):
                            st.markdown(f"**Cluster {i}** ({cluster.get('category', 'N/A')})")
                            
                            articles = cluster.get("articles", [])
                            if articles:
                                for j, article in enumerate(articles, 1):
                                    title = article.get("title", "No title")
                                    source = article.get("source", "Unknown")
                                    published = article.get("published_at", "Unknown")
                                    body = article.get("body", "")
                                    
                                    # Show article header
                                    st.markdown(f"**{j}. {title}**")
                                    st.caption(f"Source: {source} | Published: {published[:10]}")
                                    
                                    # Show more button for article body
                                    if body:
                                        with st.expander(f"Read article {j}"):
                                            st.write(body[:500] + "..." if len(body) > 500 else body)
                                    
                                    st.markdown("---")
                            else:
                                st.caption("No articles in this cluster")
                            
                            st.markdown("")
                
                # Display individual batch summaries
                if data.get("individual_summaries"):
                    with st.expander("Individual Batch Summaries"):
                        for i, summary in enumerate(data["individual_summaries"], 1):
                            st.markdown(f"**Batch {i}**")
                            st.write(summary.get("summary", ""))
                            st.markdown("---")
                
        else:
            print(f"[ERROR] n8n returned error status: {response.status_code}", file=sys.stderr)
            st.error(f"Error from n8n: {response.status_code}")
            st.code(response.text)

    except requests.exceptions.Timeout:
        print("[ERROR] Request to n8n timed out after 15 minutes", file=sys.stderr)
        st.error("Request timed out after 15 minutes")
        st.info("The summarization process is taking longer than expected. Try reducing the number of articles or time window.")
    except requests.exceptions.ConnectionError as e:
        print(f"[ERROR] Connection error to n8n: {str(e)}", file=sys.stderr)
        st.error("Could not connect to n8n")
        st.warning("Make sure n8n is running and the webhook URL is correct")
    except Exception as e:
        print(f"[ERROR] Unexpected error: {type(e).__name__} - {str(e)}", file=sys.stderr)
        st.error(f"An unexpected error occurred: {e}")
