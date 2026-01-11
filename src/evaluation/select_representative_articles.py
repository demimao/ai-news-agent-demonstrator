"""
Select 30 representative articles for M1 vs M2 comparison.

Criteria:
- Diverse topics/categories (to showcase clustering)
- Substantial content (to show M2's granularity advantage)
- Good distribution across categories
- Articles that will form clear clusters
"""

import json
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Any

def select_representative_articles(
    input_file: Path,
    output_file: Path,
    target_count: int = 30
) -> List[Dict[str, Any]]:
    """Select 30 diverse articles that will showcase M2's advantages."""
    
    # Load all articles
    with open(input_file, 'r', encoding='utf-8') as f:
        all_articles = json.load(f)
    
    print(f"Total articles: {len(all_articles)}")
    
    # Group by category
    by_category = defaultdict(list)
    for article in all_articles:
        category = article.get('category', 'none')
        by_category[category].append(article)
    
    print(f"Categories found: {list(by_category.keys())}")
    print(f"Articles per category: {[(cat, len(arts)) for cat, arts in by_category.items()]}")
    
    # Select articles with good content length (not too short, not too long)
    def article_score(article: Dict[str, Any]) -> float:
        """Score article for selection (higher = better)."""
        body = article.get('body', '')
        title = article.get('title', '')
        word_count = len((title + ' ' + body).split())
        
        # Prefer articles with 200-1000 words (substantial but not overwhelming)
        if 200 <= word_count <= 1000:
            return 1.0
        elif 100 <= word_count < 200:
            return 0.7
        elif 1000 < word_count <= 2000:
            return 0.8
        else:
            return 0.3
    
    # Sort articles by score within each category
    for category in by_category:
        by_category[category].sort(key=article_score, reverse=True)
    
    # Select articles: aim for diversity
    # Target distribution: ~5 articles per major category, ensure diversity
    selected = []
    categories_to_include = ['politics', 'business', 'media', 'sports', 'health', 'none']
    
    # Allocate articles per category (roughly equal)
    per_category = target_count // len(categories_to_include)
    remainder = target_count % len(categories_to_include)
    
    for i, category in enumerate(categories_to_include):
        count = per_category + (1 if i < remainder else 0)
        articles = by_category.get(category, [])
        
        # Take top-scoring articles from this category
        selected.extend(articles[:count])
        print(f"Selected {len(articles[:count])} articles from '{category}' category")
    
    # If we don't have enough, fill from other categories
    if len(selected) < target_count:
        remaining_needed = target_count - len(selected)
        all_sorted = sorted(
            all_articles,
            key=lambda a: (article_score(a), len(a.get('body', ''))),
            reverse=True
        )
        
        # Add articles not already selected
        for article in all_sorted:
            if len(selected) >= target_count:
                break
            if article not in selected:
                selected.append(article)
    
    # Ensure we have exactly target_count
    selected = selected[:target_count]
    
    print(f"\nSelected {len(selected)} articles")
    print(f"Category distribution:")
    selected_cats = defaultdict(int)
    for article in selected:
        selected_cats[article.get('category', 'none')] += 1
    for cat, count in sorted(selected_cats.items()):
        print(f"  {cat}: {count}")
    
    # Save selected articles
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(selected, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Saved {len(selected)} articles to {output_file}")
    
    return selected


if __name__ == "__main__":
    input_file = Path("data/input/m1_vs_m2/batch_001.json")
    output_file = Path("data/input/m1_vs_m2/batch_001.json")
    
    select_representative_articles(input_file, output_file, target_count=30)
