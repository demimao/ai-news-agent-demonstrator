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


def calculate_topic_coverage(
    cluster_summaries: Dict[str, Dict[str, Any]],
    total_articles: int,
) -> Dict[str, float]:
    """
    Calculate coverage per topic/cluster.
    
    Returns:
        Dictionary with coverage ratios per cluster
    """
    coverage = {}
    
    for cluster_id, cluster_data in cluster_summaries.items():
        articles_in_cluster = cluster_data.get("article_count", 0)
        coverage[cluster_id] = articles_in_cluster / total_articles if total_articles > 0 else 0.0
    
    return coverage
