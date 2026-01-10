"""
Visualizations for M1 vs M2 Comparison
======================================

Generates:
- Coverage ratio bar chart
- Entity retention comparison
- Topic distribution visualization
- Qualitative comparison slide
"""

from pathlib import Path
from typing import Dict, Any
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# Set style
try:
    plt.style.use('seaborn-v0_8-darkgrid')
except OSError:
    try:
        plt.style.use('seaborn-darkgrid')
    except OSError:
        plt.style.use('default')


def create_coverage_chart(
    m1_coverage: float,
    m2_coverage: float,
    output_path: Path,
    figsize: tuple = (8, 6),
):
    """Create coverage ratio bar chart comparing M1 vs M2."""
    fig, ax = plt.subplots(figsize=figsize)
    
    methods = ['M1 (BART)', 'M2 (LLaMA + Clustering)']
    coverages = [m1_coverage * 100, m2_coverage * 100]  # Convert to percentage
    
    colors = ['#4A90E2', '#50C878']  # Blue for M1, Green for M2
    bars = ax.bar(methods, coverages, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels on bars
    for i, (bar, val) in enumerate(zip(bars, coverages)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{val:.1f}%',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    # Add improvement arrow
    improvement = m2_coverage - m1_coverage
    if improvement > 0:
        ax.annotate('', xy=(1, m2_coverage * 100), xytext=(0, m1_coverage * 100),
                    arrowprops=dict(arrowstyle='->', color='green', lw=2))
        ax.text(0.5, (m1_coverage + m2_coverage) * 50 + 5,
                f'+{improvement*100:.1f}%',
                ha='center', fontsize=11, fontweight='bold', color='green')
    
    ax.set_ylabel('Coverage Ratio (%)', fontsize=12, fontweight='bold')
    ax.set_title('Article Coverage Ratio: M1 vs M2', fontsize=14, fontweight='bold', pad=20)
    ax.set_ylim(0, max(coverages) * 1.2)
    ax.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Coverage chart saved: {output_path}")


def create_entity_retention_chart(
    m1_retention: float,
    m2_retention: float,
    output_path: Path,
    figsize: tuple = (8, 6),
):
    """Create entity retention comparison chart."""
    fig, ax = plt.subplots(figsize=figsize)
    
    methods = ['M1 (BART)', 'M2 (LLaMA + Clustering)']
    retentions = [m1_retention * 100, m2_retention * 100]
    
    colors = ['#4A90E2', '#50C878']
    bars = ax.bar(methods, retentions, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars, retentions)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{val:.1f}%',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    # Add improvement arrow
    improvement = m2_retention - m1_retention
    if improvement > 0:
        ax.annotate('', xy=(1, m2_retention * 100), xytext=(0, m1_retention * 100),
                    arrowprops=dict(arrowstyle='->', color='green', lw=2))
        ax.text(0.5, (m1_retention + m2_retention) * 50 + 5,
                f'+{improvement*100:.1f}%',
                ha='center', fontsize=11, fontweight='bold', color='green')
    
    ax.set_ylabel('Entity Retention (%)', fontsize=12, fontweight='bold')
    ax.set_title('Named Entity Retention: M1 vs M2', fontsize=14, fontweight='bold', pad=20)
    ax.set_ylim(0, max(retentions) * 1.2)
    ax.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Entity retention chart saved: {output_path}")


def create_topic_distribution_chart(
    m1_dist: Dict[str, Dict[str, Any]],
    m2_dist: Dict[str, Dict[str, Any]],
    output_path: Path,
    figsize: tuple = (14, 8),
):
    """Create topic distribution visualization."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    
    # M1: Single block
    m1_total_words = sum(d.get("words", 0) for d in m1_dist.values())
    if m1_total_words > 0:
        ax1.barh([0], [m1_total_words], color='#4A90E2', alpha=0.8, edgecolor='black', linewidth=1.5)
        ax1.text(m1_total_words/2, 0, f'{m1_total_words} words\n(All Topics Combined)',
                ha='center', va='center', fontsize=11, fontweight='bold', color='white')
        ax1.set_xlim(0, m1_total_words * 1.1)
        ax1.set_ylim(-0.5, 0.5)
        ax1.set_yticks([])
        ax1.set_xlabel('Words', fontsize=11, fontweight='bold')
        ax1.set_title('M1: Single Block\n(No Topic Separation)', fontsize=12, fontweight='bold', pad=15)
    
    # M2: Clustered blocks
    if m2_dist:
        clusters = list(m2_dist.keys())
        words_per_cluster = [m2_dist[c].get("words", 0) for c in clusters]
        categories = [m2_dist[c].get("category", "Unknown")[:30] for c in clusters]  # Truncate long names
        
        y_pos = np.arange(len(clusters))
        bars = ax2.barh(y_pos, words_per_cluster, color='#50C878', alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for i, (bar, val) in enumerate(zip(bars, words_per_cluster)):
            if val > 0:
                ax2.text(val/2, bar.get_y() + bar.get_height()/2,
                        f'{val} words',
                        ha='center', va='center', fontsize=9, fontweight='bold', color='white')
        
        ax2.set_yticks(y_pos)
        ax2.set_yticklabels([f"{cat}\n({clusters[i]})" for i, cat in enumerate(categories)], fontsize=9)
        ax2.set_xlabel('Words', fontsize=11, fontweight='bold')
        ax2.set_title(f'M2: {len(clusters)} Clustered Topics\n(Balanced Representation)', fontsize=12, fontweight='bold', pad=15)
        ax2.invert_yaxis()
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Topic distribution chart saved: {output_path}")


def create_qualitative_comparison(
    m1_summary: str,
    m2_summary: str,
    output_path: Path,
    figsize: tuple = (16, 10),
    max_chars_per_section: int = 2000,
):
    """Create qualitative comparison slide with side-by-side summaries."""
    fig = plt.figure(figsize=figsize)
    
    # Truncate summaries if too long for display
    def truncate_text(text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        return text[:max_chars] + "\n\n[... truncated for display ...]"
    
    m1_display = truncate_text(m1_summary, max_chars_per_section)
    m2_display = truncate_text(m2_summary, max_chars_per_section)
    
    # Create two text boxes side by side
    ax1 = plt.subplot(1, 2, 1)
    ax1.axis('off')
    ax1.text(0.05, 0.95, 'M1: BART Hierarchical Summary', 
            transform=ax1.transAxes, fontsize=16, fontweight='bold',
            verticalalignment='top', color='#4A90E2')
    ax1.text(0.05, 0.90, m1_display,
            transform=ax1.transAxes, fontsize=11,
            verticalalignment='top', wrap=True,
            bbox=dict(boxstyle='round', facecolor='#E8F4F8', alpha=0.5, pad=10))
    
    # Add word count
    m1_words = len(m1_summary.split())
    ax1.text(0.95, 0.05, f'{m1_words} words',
            transform=ax1.transAxes, fontsize=10, style='italic',
            horizontalalignment='right', color='gray')
    
    ax2 = plt.subplot(1, 2, 2)
    ax2.axis('off')
    ax2.text(0.05, 0.95, 'M2: LLaMA + Clustering Summary',
            transform=ax2.transAxes, fontsize=16, fontweight='bold',
            verticalalignment='top', color='#50C878')
    ax2.text(0.05, 0.90, m2_display,
            transform=ax2.transAxes, fontsize=11,
            verticalalignment='top', wrap=True,
            bbox=dict(boxstyle='round', facecolor='#E8F8E8', alpha=0.5, pad=10))
    
    # Add word count
    m2_words = len(m2_summary.split())
    ax2.text(0.95, 0.05, f'{m2_words} words',
            transform=ax2.transAxes, fontsize=10, style='italic',
            horizontalalignment='right', color='gray')
    
    # Main title
    fig.suptitle('Qualitative Comparison: M1 vs M2 Summaries', 
                 fontsize=18, fontweight='bold', y=0.98)
    
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Qualitative comparison saved: {output_path}")
