"""
Article Coverage Visualization
==============================

Creates a graph showing how many articles are represented in M1 vs M2 mega summaries.
"""

import json
from pathlib import Path
from typing import List, Dict, Set
import matplotlib.pyplot as plt
import numpy as np

# Import coverage calculation functions
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.comparison_metrics import extract_keywords


def get_articles_represented(
    articles: List[Dict],
    summary_text: str,
) -> List[int]:
    """
    Determine which articles are represented in the summary.
    
    Returns:
        List of article indices (0-based) that are represented
    """
    if not articles or not summary_text:
        return []
    
    # Extract keywords from summary
    summary_keywords = set(extract_keywords(summary_text, top_k=100))
    
    if not summary_keywords:
        return []
    
    represented_indices = []
    
    for idx, article in enumerate(articles):
        # Get article text
        title = article.get("title", "")
        body = article.get("body", "") or article.get("text", "")
        article_text = f"{title}. {body}".strip() if title else body.strip()
        
        # Extract keywords from article
        article_keywords = set(extract_keywords(article_text, top_k=20))
        
        # Check if any keywords overlap
        if article_keywords & summary_keywords:
            represented_indices.append(idx)
    
    return represented_indices


def create_article_coverage_chart(
    m1_articles_represented: int,
    m2_articles_represented: int,
    total_articles: int,
    output_path: Path,
    figsize: tuple = (10, 6),
):
    """Create bar chart showing article representation counts."""
    fig, ax = plt.subplots(figsize=figsize)
    
    methods = ['M1 (BART)', 'M2 (LLaMA + Clustering)']
    represented_counts = [m1_articles_represented, m2_articles_represented]
    colors = ['#4A90E2', '#50C878']
    
    bars = ax.bar(methods, represented_counts, color=colors, 
                  edgecolor='black', linewidth=1.5, alpha=0.8)
    
    # Add value labels on bars
    for bar, count in zip(bars, represented_counts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.5,
                f'{count}/{total_articles}\n({count/total_articles*100:.1f}%)',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    # Add total articles reference line
    ax.axhline(y=total_articles, color='red', linestyle='--', linewidth=2, 
               alpha=0.5, label=f'Total Articles ({total_articles})')
    
    # Highlight which is better
    if m2_articles_represented > m1_articles_represented:
        improvement = m2_articles_represented - m1_articles_represented
        ax.text(1, m2_articles_represented + 1,
                f'* +{improvement} articles',
                ha='center', va='bottom', fontsize=11, fontweight='bold', 
                color='#FF6B35')
    
    ax.set_ylabel('Articles Represented', fontsize=13, fontweight='bold')
    ax.set_title('Article Representation in Mega Summaries: M1 vs M2', 
                 fontsize=15, fontweight='bold', pad=20)
    ax.set_ylim(0, max(represented_counts + [total_articles]) * 1.2)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    ax.legend(loc='upper left', fontsize=10)
    
    # Add note
    ax.text(0.5, -0.12, 
            'An article is considered "represented" if its keywords appear in the summary',
            transform=ax.transAxes, ha='center', fontsize=9, 
            style='italic', color='gray')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"✓ Article coverage chart saved: {output_path}")


def main():
    """Main function to generate article coverage visualization."""
    # Paths
    base_dir = Path(__file__).parent.parent.parent
    articles_file = base_dir / "data" / "input" / "m1_vs_m2" / "batch_001.json"
    summaries_file = base_dir / "data" / "output" / "m1_vs_m2_comparison" / "001_summaries_only.json"
    output_dir = base_dir / "data" / "output" / "m1_vs_m2_comparison" / "visualizations" / "001"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load articles
    print(f"Loading articles from: {articles_file}")
    with open(articles_file, 'r', encoding='utf-8') as f:
        articles = json.load(f)
    print(f"  ✓ Loaded {len(articles)} articles")
    
    # Load summaries
    print(f"\nLoading summaries from: {summaries_file}")
    with open(summaries_file, 'r', encoding='utf-8') as f:
        summaries_data = json.load(f)
    m1_summary = summaries_data.get("m1_summary", "")
    m2_summary = summaries_data.get("m2_summary", "")
    print(f"  ✓ M1 summary length: {len(m1_summary)} chars")
    print(f"  ✓ M2 summary length: {len(m2_summary)} chars")
    
    # Calculate which articles are represented
    print(f"\nCalculating article representation...")
    m1_indices = get_articles_represented(articles, m1_summary)
    m2_indices = get_articles_represented(articles, m2_summary)
    
    m1_count = len(m1_indices)
    m2_count = len(m2_indices)
    total_articles = len(articles)
    
    print(f"  ✓ M1 represents {m1_count}/{total_articles} articles ({m1_count/total_articles*100:.1f}%)")
    print(f"  ✓ M2 represents {m2_count}/{total_articles} articles ({m2_count/total_articles*100:.1f}%)")
    
    # Create visualization
    print(f"\nGenerating visualization...")
    output_path = output_dir / "article_coverage.png"
    create_article_coverage_chart(
        m1_articles_represented=m1_count,
        m2_articles_represented=m2_count,
        total_articles=total_articles,
        output_path=output_path,
    )
    
    # Print detailed breakdown
    print(f"\nDetailed Breakdown:")
    print(f"  M1 represented articles: {sorted(m1_indices)}")
    print(f"  M2 represented articles: {sorted(m2_indices)}")
    print(f"  Articles in M1 but not M2: {sorted(set(m1_indices) - set(m2_indices))}")
    print(f"  Articles in M2 but not M1: {sorted(set(m2_indices) - set(m1_indices))}")
    print(f"  Articles in both: {sorted(set(m1_indices) & set(m2_indices))}")
    print(f"  Articles in neither: {sorted(set(range(total_articles)) - set(m1_indices) - set(m2_indices))}")


if __name__ == "__main__":
    main()
