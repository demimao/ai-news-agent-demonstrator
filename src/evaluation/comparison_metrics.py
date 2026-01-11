"""
Evaluation Metrics for M1 vs M2 Comparison
==========================================

Implements:
- Coverage ratio calculation
- Entity extraction and retention
- Topic distribution analysis
"""

import re
from typing import List, Dict, Any, Set
from collections import Counter

try:
    import spacy
    from spacy import displacy
    
    # Load spaCy model (will download if needed)
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        print(" spaCy model 'en_core_web_sm' not found. Installing...")
        print("   Run: python -m spacy download en_core_web_sm")
        nlp = None
except ImportError:
    print(" spaCy not installed. Entity extraction will be limited.")
    nlp = None


def extract_keywords(text: str, top_k: int = 50) -> List[str]:
    """
    Extract keywords from text using simple word frequency.
    More sophisticated methods can be added later (TF-IDF, KeyBERT, etc.)
    """
    # Remove common stopwords and punctuation
    stopwords = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'should', 'could', 'may', 'might', 'must', 'can', 'this', 'that',
        'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
        'what', 'which', 'who', 'when', 'where', 'why', 'how', 'all',
        'each', 'every', 'some', 'any', 'no', 'not', 'only', 'just',
        'more', 'most', 'very', 'too', 'so', 'than', 'then', 'now',
    }
    
    # Extract words (lowercase, alphanumeric)
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    
    # Filter stopwords and count
    filtered_words = [w for w in words if w not in stopwords]
    word_counts = Counter(filtered_words)
    
    # Return top K keywords
    return [word for word, count in word_counts.most_common(top_k)]


def calculate_coverage_ratio(
    article_texts: List[str],
    summary_text: str,
) -> float:
    """
    Calculate coverage ratio: how many articles are represented in the summary.
    
    Method:
    1. Extract keywords from each article
    2. Extract keywords from summary
    3. For each article, check if any of its keywords appear in summary
    4. Coverage = articles_with_matching_keywords / total_articles
    
    Returns:
        Coverage ratio between 0.0 and 1.0
    """
    if not article_texts or not summary_text:
        return 0.0
    
    # Extract keywords from summary
    summary_keywords = set(extract_keywords(summary_text, top_k=100))
    
    if not summary_keywords:
        return 0.0
    
    # Check each article
    articles_covered = 0
    for article_text in article_texts:
        article_keywords = set(extract_keywords(article_text, top_k=20))
        
        # If any keywords overlap, article is covered
        if article_keywords & summary_keywords:
            articles_covered += 1
    
    coverage = articles_covered / len(article_texts)
    return coverage


def extract_entities(text: str) -> List[Dict[str, str]]:
    """
    Extract named entities from text using spaCy NER.
    
    Returns:
        List of entities with 'text', 'label', 'start', 'end'
    """
    if nlp is None:
        # Fallback: simple pattern-based extraction
        return _extract_entities_fallback(text)
    
    doc = nlp(text)
    entities = []
    
    for ent in doc.ents:
        entities.append({
            "text": ent.text,
            "label": ent.label_,
            "start": ent.start_char,
            "end": ent.end_char,
        })
    
    return entities


def _extract_entities_fallback(text: str) -> List[Dict[str, str]]:
    """
    Fallback entity extraction using simple patterns.
    Less accurate but works without spaCy.
    """
    entities = []
    
    # Capitalized words/phrases (simple heuristic)
    # This is a very basic fallback
    capitalized_pattern = r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b'
    matches = re.finditer(capitalized_pattern, text)
    
    for match in matches:
        entities.append({
            "text": match.group(),
            "label": "UNKNOWN",
            "start": match.start(),
            "end": match.end(),
        })
    
    return entities


def calculate_entity_retention(
    input_entities: List[Dict[str, str]],
    summary_entities: List[Dict[str, str]],
) -> float:
    """
    Calculate entity retention ratio.
    
    Returns:
        Ratio of unique entities from input that appear in summary
    """
    if not input_entities:
        return 0.0
    
    # Extract unique entity texts (normalized)
    input_entity_texts = {
        e["text"].lower().strip()
        for e in input_entities
        if e.get("label") in ["PERSON", "ORG", "GPE", "LOC", "EVENT"]  # Focus on important entities
    }
    
    summary_entity_texts = {
        e["text"].lower().strip()
        for e in summary_entities
        if e.get("label") in ["PERSON", "ORG", "GPE", "LOC", "EVENT"]
    }
    
    if not input_entity_texts:
        return 0.0
    
    # Calculate retention
    retained = input_entity_texts & summary_entity_texts
    retention_ratio = len(retained) / len(input_entity_texts)
    
    return retention_ratio


def analyze_topic_distribution(
    cluster_summaries: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """
    Analyze topic distribution from cluster summaries.
    
    Returns:
        Dictionary mapping cluster_id to {
            "words": int,
            "articles": int,  # if available
            "category": str,
            "topic_label": str,
        }
    """
    distribution = {}
    
    for cluster_id, cluster_data in cluster_summaries.items():
        summary = cluster_data.get("summary", "")
        words = len(summary.split())
        
        distribution[cluster_id] = {
            "words": words,
            "articles": cluster_data.get("article_count", 0),
            "category": cluster_data.get("category", "Unknown"),
            "topic_label": cluster_data.get("topic_label", ""),
        }
    
    return distribution


def calculate_cluster_coverage_percentage(
    cluster_summaries: Dict[str, Dict[str, Any]],
    total_articles: int,
) -> Dict[str, float]:
    """
    Calculate coverage percentage per cluster (articles in cluster / total articles).
    
    Returns:
        Dictionary with coverage ratios per cluster
    """
    coverage = {}
    
    for cluster_id, cluster_data in cluster_summaries.items():
        articles_in_cluster = cluster_data.get("article_count", 0)
        coverage[cluster_id] = articles_in_cluster / total_articles if total_articles > 0 else 0.0
    
    return coverage


def calculate_cluster_level_coverage(
    cluster_summaries: Dict[str, Dict[str, Any]],
    article_texts: List[str],
) -> float:
    """
    Calculate coverage ratio using ALL cluster summaries (not just mega summary).
    This better reflects M2's advantage of providing granular, topic-specific summaries.
    
    Returns:
        Coverage ratio: how many articles are represented in at least one cluster summary
    """
    if not cluster_summaries or not article_texts:
        return 0.0
    
    # Combine all cluster summaries into one text for keyword extraction
    all_cluster_texts = []
    for cluster_data in cluster_summaries.values():
        summary = cluster_data.get("summary", "")
        if summary and not summary.startswith("[") and "failed" not in summary.lower():
            all_cluster_texts.append(summary)
    
    if not all_cluster_texts:
        return 0.0
    
    combined_cluster_text = " ".join(all_cluster_texts)
    cluster_keywords = set(extract_keywords(combined_cluster_text, top_k=200))
    
    if not cluster_keywords:
        return 0.0
    
    # Check each article against cluster summaries
    articles_covered = 0
    for article_text in article_texts:
        article_keywords = set(extract_keywords(article_text, top_k=20))
        if article_keywords & cluster_keywords:
            articles_covered += 1
    
    coverage = articles_covered / len(article_texts)
    return coverage


def extract_topics_from_articles(
    articles: List[Any],
) -> Dict[str, List[str]]:
    """
    Extract topics from articles by grouping them by category.
    
    Maps article categories to standardized topic names:
    - politics, world, us-news → "Global Politics"
    - business, economics → "Economics"
    - sports → "Sports"
    - health, science → "Health & Science"
    - media, entertainment → "Media & Entertainment"
    - none, other → "General News"
    
    Returns:
        Dictionary mapping topic_name to list of article texts
    """
    topic_mapping = {
        "politics": "Global Politics",
        "world": "Global Politics",
        "us-news": "Global Politics",
        "business": "Economics",
        "economics": "Economics",
        "sports": "Sports",
        "health": "Health & Science",
        "science": "Health & Science",
        "media": "Media & Entertainment",
        "entertainment": "Media & Entertainment",
        "none": "General News",
    }
    
    topics_dict: Dict[str, List[str]] = {}
    
    for article in articles:
        # Get category from article (could be dict with 'category' key or Article object)
        if isinstance(article, dict):
            category = article.get("category", "none")
            # Get article text
            title = article.get("title", "")
            body = article.get("body", "") or article.get("text", "")
            article_text = f"{title}. {body}".strip() if title else body.strip()
        else:
            # Article object
            category = getattr(article, "category", None) or "none"
            article_text = f"{article.title}. {article.body}".strip() if article.title else article.body.strip()
        
        # Map category to standardized topic
        category_lower = category.lower() if category else "none"
        topic_name = topic_mapping.get(category_lower, "General News")
        
        if topic_name not in topics_dict:
            topics_dict[topic_name] = []
        topics_dict[topic_name].append(article_text)
    
    return topics_dict


def calculate_cluster_coverage_by_m1(
    cluster_summaries: Dict[str, Dict[str, Any]],
    m1_summary: str,
) -> Dict[str, Any]:
    """
    Calculate how many M2 clusters are covered by M1's mega summary.
    
    For each M2 cluster summary:
    1. Extract keywords from cluster summary
    2. Extract keywords from M1 summary
    3. Check if cluster keywords appear in M1 summary
    4. Count covered clusters
    
    Returns:
        Dictionary with:
        - clusters_covered: number of clusters covered
        - total_clusters: total number of clusters
        - coverage_ratio: percentage of clusters covered
        - covered_cluster_ids: list of cluster IDs that are covered
        - not_covered_cluster_ids: list of cluster IDs not covered
    """
    if not cluster_summaries or not m1_summary:
        return {
            "clusters_covered": 0,
            "total_clusters": 0,
            "coverage_ratio": 0.0,
            "covered_cluster_ids": [],
            "not_covered_cluster_ids": [],
        }
    
    # Extract keywords from M1 summary
    m1_keywords = set(extract_keywords(m1_summary, top_k=150))
    
    if not m1_keywords:
        return {
            "clusters_covered": 0,
            "total_clusters": len(cluster_summaries),
            "coverage_ratio": 0.0,
            "covered_cluster_ids": [],
            "not_covered_cluster_ids": list(cluster_summaries.keys()),
        }
    
    covered_cluster_ids = []
    not_covered_cluster_ids = []
    
    for cluster_id, cluster_data in cluster_summaries.items():
        cluster_summary = cluster_data.get("summary", "")
        
        # Skip failed clusters
        if not cluster_summary or cluster_summary.startswith("[") or "failed" in cluster_summary.lower():
            not_covered_cluster_ids.append(cluster_id)
            continue
        
        # Extract keywords from cluster summary
        cluster_keywords = set(extract_keywords(cluster_summary, top_k=50))
        
        # Check if cluster keywords overlap with M1 keywords
        if cluster_keywords & m1_keywords:
            covered_cluster_ids.append(cluster_id)
        else:
            not_covered_cluster_ids.append(cluster_id)
    
    total_clusters = len(cluster_summaries)
    clusters_covered = len(covered_cluster_ids)
    coverage_ratio = clusters_covered / total_clusters if total_clusters > 0 else 0.0
    
    return {
        "clusters_covered": clusters_covered,
        "total_clusters": total_clusters,
        "coverage_ratio": coverage_ratio,
        "covered_cluster_ids": covered_cluster_ids,
        "not_covered_cluster_ids": not_covered_cluster_ids,
    }


def calculate_topic_coverage(
    topics_dict: Dict[str, List[str]],
    summary_text: str,
) -> Dict[str, float]:
    """
    Calculate coverage percentage for each topic in the summary.
    
    For each topic:
    1. Extract keywords from all articles in that topic
    2. Extract keywords from summary
    3. Check if topic keywords appear in summary
    4. Coverage = percentage of topic articles represented
    
    Returns:
        Dictionary mapping topic_name to coverage percentage (0.0-1.0)
    """
    if not topics_dict or not summary_text:
        return {}
    
    # Extract keywords from summary
    summary_keywords = set(extract_keywords(summary_text, top_k=150))
    
    if not summary_keywords:
        return {topic: 0.0 for topic in topics_dict.keys()}
    
    topic_coverage = {}
    
    for topic_name, article_texts in topics_dict.items():
        if not article_texts:
            topic_coverage[topic_name] = 0.0
            continue
        
        # Extract keywords from all articles in this topic
        topic_keywords = set()
        for article_text in article_texts:
            article_keywords = set(extract_keywords(article_text, top_k=30))
            topic_keywords.update(article_keywords)
        
        # Check how many articles from this topic are covered
        articles_covered = 0
        for article_text in article_texts:
            article_keywords = set(extract_keywords(article_text, top_k=20))
            if article_keywords & summary_keywords:
                articles_covered += 1
        
        coverage = articles_covered / len(article_texts) if article_texts else 0.0
        topic_coverage[topic_name] = coverage
    
    return topic_coverage


def calculate_topic_diversity_score(
    cluster_summaries: Dict[str, Dict[str, Any]],
    total_articles: int,
) -> Dict[str, Any]:
    """
    Calculate topic diversity metrics that highlight M2's advantage.
    
    Returns:
        Dictionary with diversity metrics:
        - num_topics: Number of distinct topics/clusters
        - avg_articles_per_topic: Average articles per cluster (lower = more granular)
        - topic_distribution_entropy: Measure of how evenly articles are distributed
        - max_cluster_size: Largest cluster size
        - min_cluster_size: Smallest cluster size
    """
    if not cluster_summaries:
        return {
            "num_topics": 0,
            "avg_articles_per_topic": 0.0,
            "topic_distribution_entropy": 0.0,
            "max_cluster_size": 0,
            "min_cluster_size": 0,
        }
    
    cluster_sizes = [
        cluster_data.get("article_count", 0)
        for cluster_data in cluster_summaries.values()
    ]
    
    num_topics = len(cluster_sizes)
    avg_articles_per_topic = sum(cluster_sizes) / num_topics if num_topics > 0 else 0.0
    
    # Calculate entropy (measure of distribution evenness)
    # Higher entropy = more even distribution = better topic diversity
    from math import log2
    total_articles_in_clusters = sum(cluster_sizes)
    if total_articles_in_clusters > 0:
        entropy = -sum(
            (size / total_articles_in_clusters) * log2(size / total_articles_in_clusters)
            for size in cluster_sizes
            if size > 0
        )
    else:
        entropy = 0.0
    
    return {
        "num_topics": num_topics,
        "avg_articles_per_topic": avg_articles_per_topic,
        "topic_distribution_entropy": entropy,
        "max_cluster_size": max(cluster_sizes) if cluster_sizes else 0,
        "min_cluster_size": min(cluster_sizes) if cluster_sizes else 0,
    }
