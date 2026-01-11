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
from typing import Dict, Any, Optional, List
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
    m2_cluster_level: Optional[float] = None,
    output_path: Optional[Path] = None,
    figsize: tuple = (10, 6),
):
    """Create enhanced coverage ratio chart showing M1 vs M2 (with cluster-level option)."""
    fig, ax = plt.subplots(figsize=figsize)
    
    # Prepare data
    if m2_cluster_level is not None:
        # Show both M2 mega and cluster-level coverage
        methods = ['M1\n(Single Summary)', 'M2 Mega\nSummary', 'M2 All Clusters\n(Recommended)']
        coverages = [m1_coverage * 100, m2_coverage * 100, m2_cluster_level * 100]
        colors = ['#4A90E2', '#90C878', '#50C878']  # Blue, Light Green, Dark Green
        alpha_values = [0.8, 0.6, 0.9]
    else:
        methods = ['M1 (BART)', 'M2 (LLaMA + Clustering)']
        coverages = [m1_coverage * 100, m2_coverage * 100]
        colors = ['#4A90E2', '#50C878']
        alpha_values = [0.8, 0.8]
    
    bars = ax.bar(methods, coverages, color=colors, edgecolor='black', linewidth=1.5)
    
    # Set alpha individually for each bar
    for bar, alpha_val in zip(bars, alpha_values):
        bar.set_alpha(alpha_val)
    
    # Add value labels on bars
    for i, (bar, val) in enumerate(zip(bars, coverages)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                f'{val:.1f}%',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Highlight best M2 coverage
    if m2_cluster_level is not None and m2_cluster_level > m1_coverage:
        best_m2_idx = 2
        ax.text(bars[best_m2_idx].get_x() + bars[best_m2_idx].get_width()/2., 
                coverages[best_m2_idx] + 3,
                '⭐ Best',
                ha='center', va='bottom', fontsize=10, fontweight='bold', color='#FF6B35')
    
    # Add improvement annotation
    best_m2 = m2_cluster_level if m2_cluster_level is not None else m2_coverage
    improvement = best_m2 - m1_coverage
    if improvement > 0:
        ax.annotate('', xy=(len(methods)-1, best_m2 * 100), xytext=(0, m1_coverage * 100),
                    arrowprops=dict(arrowstyle='->', color='green', lw=2.5))
        ax.text(len(methods)/2 - 0.5, (m1_coverage + best_m2) * 50 + 5,
                f'+{improvement*100:.1f}%',
                ha='center', fontsize=12, fontweight='bold', color='green',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8))
    
    ax.set_ylabel('Coverage Ratio (%)', fontsize=13, fontweight='bold')
    ax.set_title('Article Coverage: M1 vs M2 Comparison', fontsize=15, fontweight='bold', pad=20)
    ax.set_ylim(0, max(coverages) * 1.25)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    # Add note if cluster-level is shown
    if m2_cluster_level is not None:
        ax.text(0.5, -0.12, 'Note: M2 provides granular cluster summaries for better topic coverage',
                transform=ax.transAxes, ha='center', fontsize=9, style='italic', color='gray')
    
    plt.tight_layout()
    if output_path:
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    if output_path:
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
        # ONLY use LLaMA-generated topic_label - NEVER use category
        # topic_label is generated by generate_cluster_topic_label() using LLaMA
        labels = []
        for c in clusters:
            topic_label = m2_dist[c].get("topic_label", "").strip()
            if topic_label:
                # Use LLaMA-generated topic label (e.g., "Nuclear Security Concerns", "Election Lawsuits")
                labels.append(topic_label[:45])
            else:
                # If no LLaMA topic label available, show cluster ID only
                # Do NOT use category - category is different from topic_label
                labels.append(f"{c}")
        
        y_pos = np.arange(len(clusters))
        bars = ax2.barh(y_pos, words_per_cluster, color='#50C878', alpha=0.8, edgecolor='black', linewidth=1.5)
        
        # Add value labels
        for i, (bar, val) in enumerate(zip(bars, words_per_cluster)):
            if val > 0:
                ax2.text(val/2, bar.get_y() + bar.get_height()/2,
                        f'{val} words',
                        ha='center', va='center', fontsize=9, fontweight='bold', color='white')
        
        # Display LLaMA-generated topic labels prominently
        ax2.set_yticks(y_pos)
        # Show LLaMA topic label on first line, cluster ID on second line
        ytick_labels = []
        for i, label in enumerate(labels):
            cluster_id = clusters[i]
            # Check if this is a real topic label (not just cluster ID)
            if label != cluster_id and not label.startswith("cluster_"):
                # Real LLaMA topic label - show it with cluster ID
                ytick_labels.append(f"{label}\n({cluster_id})")
            else:
                # No topic label - just show cluster ID
                ytick_labels.append(f"{cluster_id}")
        ax2.set_yticklabels(ytick_labels, fontsize=9)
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
    
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Qualitative comparison saved: {output_path}")


def create_topic_diversity_chart(
    m1_num_topics: int,
    m2_num_topics: int,
    m2_avg_articles_per_topic: float,
    output_path: Path,
    figsize: tuple = (10, 6),
):
    """Create chart highlighting M2's topic diversity advantage."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    
    # Left: Number of topics comparison
    methods = ['M1', 'M2']
    num_topics = [m1_num_topics, m2_num_topics]
    colors = ['#4A90E2', '#50C878']
    
    bars1 = ax1.bar(methods, num_topics, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for bar, val in zip(bars1, num_topics):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.2,
                f'{int(val)}',
                ha='center', va='bottom', fontsize=14, fontweight='bold')
    
    # Highlight M2 advantage
    ax1.text(1, m2_num_topics + 0.5, f'{m2_num_topics}x more topics',
             ha='center', fontsize=11, fontweight='bold', color='green',
             bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8))
    
    ax1.set_ylabel('Number of Topics', fontsize=12, fontweight='bold')
    ax1.set_title('Topic Diversity', fontsize=14, fontweight='bold', pad=15)
    ax1.set_ylim(0, max(num_topics) * 1.3)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_axisbelow(True)
    
    # Right: Articles per topic (lower is better = more granular)
    ax2.barh([0], [m1_num_topics if m1_num_topics > 0 else 1], 
             color='#4A90E2', alpha=0.8, edgecolor='black', linewidth=1.5, label='M1')
    ax2.barh([1], [m2_avg_articles_per_topic], 
             color='#50C878', alpha=0.8, edgecolor='black', linewidth=1.5, label='M2')
    
    ax2.set_xlabel('Average Articles per Topic', fontsize=12, fontweight='bold')
    ax2.set_title('Granularity (Lower = Better)', fontsize=14, fontweight='bold', pad=15)
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels(['M1', 'M2'], fontsize=11, fontweight='bold')
    ax2.invert_yaxis()
    ax2.grid(axis='x', alpha=0.3, linestyle='--')
    ax2.set_axisbelow(True)
    
    # Add value labels
    ax2.text(m1_num_topics/2, 0, f'{m1_num_topics:.1f}',
             ha='center', va='center', fontsize=12, fontweight='bold', color='white')
    ax2.text(m2_avg_articles_per_topic/2, 1, f'{m2_avg_articles_per_topic:.1f}',
             ha='center', va='center', fontsize=12, fontweight='bold', color='white')
    
    # Highlight M2 advantage
    improvement_factor = m1_num_topics / m2_avg_articles_per_topic if m2_avg_articles_per_topic > 0 else 0
    if improvement_factor > 1:
        ax2.text(m2_avg_articles_per_topic + 1, 1, f'{improvement_factor:.1f}x more granular',
                ha='left', va='center', fontsize=10, fontweight='bold', color='green',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
    
    plt.suptitle('M2 Advantage: Topic Organization & Granularity', 
                 fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Topic diversity chart saved: {output_path}")


def create_comprehensive_summary_chart(
    m1_words: int,
    m2_mega_words: int,
    m2_total_cluster_words: int,
    m2_cluster_count: int,
    output_path: Path,
    figsize: tuple = (10, 6),
):
    """Create chart showing total content comparison."""
    fig, ax = plt.subplots(figsize=figsize)
    
    methods = ['M1\n(Single Summary)', 'M2 Mega\nSummary', 'M2 Total\n(All Clusters)']
    word_counts = [m1_words, m2_mega_words, m2_total_cluster_words]
    colors = ['#4A90E2', '#90C878', '#50C878']
    alpha_values = [0.8, 0.6, 0.9]
    
    bars = ax.bar(methods, word_counts, color=colors, edgecolor='black', linewidth=1.5)
    
    # Set alpha individually for each bar
    for bar, alpha_val in zip(bars, alpha_values):
        bar.set_alpha(alpha_val)
    
    # Add value labels
    for bar, val in zip(bars, word_counts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + max(word_counts) * 0.02,
                f'{val:,} words',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Highlight M2 total advantage
    if m2_total_cluster_words > m1_words:
        improvement = (m2_total_cluster_words / m1_words - 1) * 100
        ax.text(2, m2_total_cluster_words + max(word_counts) * 0.08,
                f'⭐ {improvement:.0f}% more content\n({m2_cluster_count} topic summaries)',
                ha='center', fontsize=10, fontweight='bold', color='#FF6B35',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.9))
    
    ax.set_ylabel('Total Words', fontsize=13, fontweight='bold')
    ax.set_title('Content Comprehensiveness: M1 vs M2', fontsize=15, fontweight='bold', pad=20)
    ax.set_ylim(0, max(word_counts) * 1.2)
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Comprehensive summary chart saved: {output_path}")


def create_pipeline_performance_chart(
    m1_processing_time: float,
    m2_processing_time: float,
    m1_articles_per_second: float,
    m2_articles_per_second: float,
    output_path: Path,
    figsize: tuple = (12, 6),
):
    """Create pipeline performance comparison chart."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    
    # Left: Processing time comparison
    methods = ['M1 (BART)', 'M2 (LLaMA + Clustering)']
    times_minutes = [m1_processing_time / 60, m2_processing_time / 60]
    colors = ['#4A90E2', '#50C878']
    
    bars1 = ax1.bar(methods, times_minutes, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for bar, val in zip(bars1, times_minutes):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height + max(times_minutes) * 0.02,
                f'{val:.1f} min',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax1.set_ylabel('Processing Time (minutes)', fontsize=12, fontweight='bold')
    ax1.set_title('Pipeline Processing Time', fontsize=14, fontweight='bold', pad=15)
    ax1.set_ylim(0, max(times_minutes) * 1.15)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_axisbelow(True)
    
    # Right: Throughput (articles per second)
    throughput = [m1_articles_per_second, m2_articles_per_second]
    bars2 = ax2.bar(methods, throughput, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for bar, val in zip(bars2, throughput):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height + max(throughput) * 0.02,
                f'{val:.3f} art/s',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax2.set_ylabel('Throughput (articles/second)', fontsize=12, fontweight='bold')
    ax2.set_title('Processing Throughput', fontsize=14, fontweight='bold', pad=15)
    ax2.set_ylim(0, max(throughput) * 1.15)
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    ax2.set_axisbelow(True)
    
    plt.suptitle('Pipeline Performance: M1 vs M2', 
                 fontsize=16, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Pipeline performance chart saved: {output_path}")


def create_pipeline_stage_breakdown(
    m2_stages: Dict[str, float],
    output_path: Path,
    figsize: tuple = (10, 6),
):
    """Create M2 pipeline stage breakdown chart."""
    fig, ax = plt.subplots(figsize=figsize)
    
    stages = list(m2_stages.keys())
    times = [m2_stages[stage] / 60 for stage in stages]  # Convert to minutes
    
    # Create horizontal bar chart
    y_pos = np.arange(len(stages))
    bars = ax.barh(y_pos, times, color='#50C878', alpha=0.8, edgecolor='black', linewidth=1.5)
    
    # Add value labels
    for i, (bar, val) in enumerate(zip(bars, times)):
        width = bar.get_width()
        ax.text(width + max(times) * 0.02, bar.get_y() + bar.get_height()/2,
                f'{val:.1f} min',
                ha='left', va='center', fontsize=10, fontweight='bold')
    
    # Add percentage labels
    total_time = sum(times)
    for i, (bar, val) in enumerate(zip(bars, times)):
        pct = (val / total_time) * 100 if total_time > 0 else 0
        ax.text(bar.get_width()/2, bar.get_y() + bar.get_height()/2,
                f'{pct:.0f}%',
                ha='center', va='center', fontsize=9, fontweight='bold', color='white')
    
    ax.set_yticks(y_pos)
    ax.set_yticklabels([s.replace('_', ' ').title() for s in stages], fontsize=11)
    ax.set_xlabel('Time (minutes)', fontsize=12, fontweight='bold')
    ax.set_title(f'M2 Pipeline Stage Breakdown\n(Total: {total_time:.1f} minutes)', 
                 fontsize=14, fontweight='bold', pad=15)
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Pipeline stage breakdown saved: {output_path}")


def create_efficiency_comparison(
    m1_metrics: Dict[str, Any],
    m2_metrics: Dict[str, Any],
    output_path: Path,
    figsize: tuple = (14, 8),
):
    """Create comprehensive efficiency comparison chart."""
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=figsize)
    
    methods = ['M1', 'M2']
    colors = ['#4A90E2', '#50C878']
    
    # 1. Coverage per minute (efficiency metric)
    m1_coverage_per_min = m1_metrics['coverage'] / (m1_metrics['time'] / 60) if m1_metrics['time'] > 0 else 0
    m2_coverage_per_min = m2_metrics['coverage'] / (m2_metrics['time'] / 60) if m2_metrics['time'] > 0 else 0
    coverage_efficiency = [m1_coverage_per_min, m2_coverage_per_min]
    
    bars1 = ax1.bar(methods, coverage_efficiency, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    for bar, val in zip(bars1, coverage_efficiency):
        ax1.text(bar.get_x() + bar.get_width()/2., bar.get_height() + max(coverage_efficiency) * 0.02,
                f'{val:.3f}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax1.set_ylabel('Coverage per Minute', fontsize=11, fontweight='bold')
    ax1.set_title('Coverage Efficiency', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_axisbelow(True)
    
    # 2. Topics per minute
    m1_topics_per_min = 1 / (m1_metrics['time'] / 60) if m1_metrics['time'] > 0 else 0
    m2_topics_per_min = m2_metrics['num_topics'] / (m2_metrics['time'] / 60) if m2_metrics['time'] > 0 else 0
    topics_efficiency = [m1_topics_per_min, m2_topics_per_min]
    
    bars2 = ax2.bar(methods, topics_efficiency, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    for bar, val in zip(bars2, topics_efficiency):
        ax2.text(bar.get_x() + bar.get_width()/2., bar.get_height() + max(topics_efficiency) * 0.02,
                f'{val:.2f}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax2.set_ylabel('Topics per Minute', fontsize=11, fontweight='bold')
    ax2.set_title('Topic Generation Rate', fontsize=12, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3, linestyle='--')
    ax2.set_axisbelow(True)
    
    # 3. Words per minute
    m1_words_per_min = m1_metrics['words'] / (m1_metrics['time'] / 60) if m1_metrics['time'] > 0 else 0
    m2_words_per_min = m2_metrics['total_words'] / (m2_metrics['time'] / 60) if m2_metrics['time'] > 0 else 0
    words_efficiency = [m1_words_per_min, m2_words_per_min]
    
    bars3 = ax3.bar(methods, words_efficiency, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    for bar, val in zip(bars3, words_efficiency):
        ax3.text(bar.get_x() + bar.get_width()/2., bar.get_height() + max(words_efficiency) * 0.02,
                f'{val:.0f}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax3.set_ylabel('Words per Minute', fontsize=11, fontweight='bold')
    ax3.set_title('Content Generation Rate', fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3, linestyle='--')
    ax3.set_axisbelow(True)
    
    # 4. Value score (composite metric: coverage * topics / time)
    m1_value = (m1_metrics['coverage'] * 1) / (m1_metrics['time'] / 60) if m1_metrics['time'] > 0 else 0
    m2_value = (m2_metrics['coverage'] * m2_metrics['num_topics']) / (m2_metrics['time'] / 60) if m2_metrics['time'] > 0 else 0
    value_scores = [m1_value, m2_value]
    
    bars4 = ax4.bar(methods, value_scores, color=colors, alpha=0.8, edgecolor='black', linewidth=1.5)
    for bar, val in zip(bars4, value_scores):
        ax4.text(bar.get_x() + bar.get_width()/2., bar.get_height() + max(value_scores) * 0.02,
                f'{val:.2f}',
                ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # Highlight M2 advantage
    if m2_value > m1_value:
        improvement = ((m2_value / m1_value - 1) * 100) if m1_value > 0 else 0
        ax4.text(1, m2_value + max(value_scores) * 0.08,
                f'⭐ {improvement:.0f}% better',
                ha='center', fontsize=10, fontweight='bold', color='green',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.9))
    
    ax4.set_ylabel('Value Score\n(Coverage × Topics / Time)', fontsize=11, fontweight='bold')
    ax4.set_title('Overall Efficiency Score', fontsize=12, fontweight='bold')
    ax4.grid(axis='y', alpha=0.3, linestyle='--')
    ax4.set_axisbelow(True)
    
    plt.suptitle('Pipeline Efficiency Comparison: M1 vs M2', 
                 fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"   ✓ Efficiency comparison chart saved: {output_path}")


def create_topic_representation_chart(
    m1_topic_coverage: Dict[str, float],
    m2_topic_coverage: Dict[str, float],
    output_path: Optional[Path] = None,
    figsize: tuple = (14, 8),
):
    """
    Create grouped bar chart showing topic-level coverage for M1 vs M2.
    
    Shows which topics from input articles are represented in each summary method.
    Clearly indicates topics covered by M1 vs M2.
    """
    if not m1_topic_coverage and not m2_topic_coverage:
        print("   ⚠ No topic coverage data available for visualization")
        return
    
    # Get all unique topics (union of both dictionaries)
    all_topics = sorted(set(list(m1_topic_coverage.keys()) + list(m2_topic_coverage.keys())))
    
    if not all_topics:
        print("   ⚠ No topics found for visualization")
        return
    
    fig, ax = plt.subplots(figsize=figsize)
    
    # Prepare data
    x = np.arange(len(all_topics))
    width = 0.35
    
    m1_values = [m1_topic_coverage.get(topic, 0.0) * 100 for topic in all_topics]
    m2_values = [m2_topic_coverage.get(topic, 0.0) * 100 for topic in all_topics]
    
    # Determine which topics are covered by each method (coverage > 0%)
    m1_covered_topics = [topic for i, topic in enumerate(all_topics) if m1_values[i] > 0]
    m2_covered_topics = [topic for i, topic in enumerate(all_topics) if m2_values[i] > 0]
    
    # Create bars with different styling for covered vs not covered
    bars1 = []
    bars2 = []
    for i, topic in enumerate(all_topics):
        m1_val = m1_values[i]
        m2_val = m2_values[i]
        
        # M1 bar - darker if covered, lighter if not
        color1 = '#4A90E2' if m1_val > 0 else '#B0C4DE'  # Blue if covered, light blue if not
        alpha1 = 0.9 if m1_val > 0 else 0.4
        bar1 = ax.bar(x[i] - width/2, m1_val, width, 
                     color=color1, edgecolor='black', linewidth=1.2, alpha=alpha1)
        bars1.append(bar1[0])
        
        # M2 bar - darker if covered, lighter if not
        color2 = '#50C878' if m2_val > 0 else '#90EE90'  # Green if covered, light green if not
        alpha2 = 0.9 if m2_val > 0 else 0.4
        bar2 = ax.bar(x[i] + width/2, m2_val, width, 
                     color=color2, edgecolor='black', linewidth=1.2, alpha=alpha2)
        bars2.append(bar2[0])
    
    # Add value labels on bars (only for covered topics)
    for i, (bar1, bar2, m1_val, m2_val) in enumerate(zip(bars1, bars2, m1_values, m2_values)):
        if m1_val > 0:
            ax.text(bar1.get_x() + bar1.get_width()/2., m1_val + 1,
                    f'{m1_val:.1f}%',
                    ha='center', va='bottom', fontsize=9, fontweight='bold')
        if m2_val > 0:
            ax.text(bar2.get_x() + bar2.get_width()/2., m2_val + 1,
                    f'{m2_val:.1f}%',
                    ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    # Highlight topics where M2 has better coverage
    for i, topic in enumerate(all_topics):
        m1_val = m1_topic_coverage.get(topic, 0.0)
        m2_val = m2_topic_coverage.get(topic, 0.0)
        if m2_val > m1_val and m2_val > 0:
            # Add star annotation
            ax.text(i, max(m1_val, m2_val) * 100 + 5,
                    '*',
                    ha='center', va='bottom', fontsize=14, fontweight='bold', color='#FF6B35')
    
    # Customize axes
    ax.set_xlabel('Topics', fontsize=13, fontweight='bold')
    ax.set_ylabel('Coverage (%)', fontsize=13, fontweight='bold')
    ax.set_title('Topic Representation: Topics Covered by M1 vs M2', 
                 fontsize=15, fontweight='bold', pad=20)
    ax.set_xticks(x)
    ax.set_xticklabels(all_topics, rotation=45, ha='right', fontsize=10)
    ax.set_ylim(0, max(max(m1_values + m2_values) * 1.3, 10))
    
    # Create custom legend showing covered vs not covered
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#4A90E2', alpha=0.9, edgecolor='black', label='M1 (BART) - Topics Covered'),
        Patch(facecolor='#B0C4DE', alpha=0.4, edgecolor='black', label='M1 - Topics Not Covered'),
        Patch(facecolor='#50C878', alpha=0.9, edgecolor='black', label='M2 (LLaMA + Clustering) - Topics Covered'),
        Patch(facecolor='#90EE90', alpha=0.4, edgecolor='black', label='M2 - Topics Not Covered'),
    ]
    ax.legend(handles=legend_elements, loc='upper left', fontsize=10, framealpha=0.9)
    
    ax.grid(axis='y', alpha=0.3, linestyle='--')
    ax.set_axisbelow(True)
    
    # Add summary annotation showing which topics are covered
    m1_only_topics = [t for t in m1_covered_topics if t not in m2_covered_topics]
    m2_only_topics = [t for t in m2_covered_topics if t not in m1_covered_topics]
    both_topics = [t for t in m1_covered_topics if t in m2_covered_topics]
    neither_topics = [t for t in all_topics if t not in m1_covered_topics and t not in m2_covered_topics]
    
    summary_lines = []
    if m1_covered_topics:
        summary_lines.append(f"M1 covers: {', '.join(m1_covered_topics)} ({len(m1_covered_topics)} topics)")
    if m2_covered_topics:
        summary_lines.append(f"M2 covers: {', '.join(m2_covered_topics)} ({len(m2_covered_topics)} topics)")
    if both_topics:
        summary_lines.append(f"Both cover: {', '.join(both_topics)} ({len(both_topics)} topics)")
    if m2_only_topics:
        summary_lines.append(f"M2 only: {', '.join(m2_only_topics)} ({len(m2_only_topics)} topics)")
    if m1_only_topics:
        summary_lines.append(f"M1 only: {', '.join(m1_only_topics)} ({len(m1_only_topics)} topics)")
    
    summary_text = " | ".join(summary_lines)
    ax.text(0.5, -0.18, 
            summary_text,
            transform=ax.transAxes, ha='center', fontsize=8, 
            style='italic', color='gray',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.8))
    
    # Add note about star indicator
    if any(m2_topic_coverage.get(topic, 0.0) > m1_topic_coverage.get(topic, 0.0) for topic in all_topics):
        ax.text(0.5, -0.25,
                '* indicates topics where M2 has better coverage than M1',
                transform=ax.transAxes, ha='center', fontsize=8,
                style='italic', color='#FF6B35')
    
    plt.tight_layout()
    if output_path:
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    if output_path:
        print(f"   ✓ Topic representation chart saved: {output_path}")


def create_cluster_coverage_chart(
    clusters_covered: int,
    total_clusters: int,
    covered_cluster_ids: List[str],
    not_covered_cluster_ids: List[str],
    output_path: Optional[Path] = None,
    figsize: tuple = (10, 6),
):
    """
    Create chart showing how many M2 clusters are covered by M1's mega summary.
    
    Shows:
    - Number of clusters covered vs not covered
    - Percentage coverage
    - List of covered and not covered cluster IDs
    """
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)
    
    # Left: Bar chart showing covered vs not covered
    categories = ['Covered by M1', 'Not Covered']
    counts = [clusters_covered, len(not_covered_cluster_ids)]
    colors = ['#4A90E2', '#CCCCCC']
    
    bars = ax1.bar(categories, counts, color=colors, edgecolor='black', linewidth=1.5, alpha=0.8)
    
    # Add value labels on bars
    for bar, count in zip(bars, counts):
        height = bar.get_height()
        percentage = (count / total_clusters * 100) if total_clusters > 0 else 0
        ax1.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{count}/{total_clusters}\n({percentage:.1f}%)',
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    ax1.set_ylabel('Number of Clusters', fontsize=12, fontweight='bold')
    ax1.set_title('M2 Clusters Covered by M1', fontsize=14, fontweight='bold', pad=15)
    ax1.set_ylim(0, max(counts) * 1.25)
    ax1.grid(axis='y', alpha=0.3, linestyle='--')
    ax1.set_axisbelow(True)
    
    # Right: Text list of covered and not covered clusters
    ax2.axis('off')
    
    # Create text content
    coverage_text = f"M1 Covers {clusters_covered}/{total_clusters} M2 Clusters ({clusters_covered/total_clusters*100:.1f}%)"
    ax2.text(0.1, 0.95, coverage_text, transform=ax2.transAxes,
            fontsize=14, fontweight='bold', color='#4A90E2',
            verticalalignment='top')
    
    y_pos = 0.85
    if covered_cluster_ids:
        ax2.text(0.1, y_pos, "Covered Clusters:", transform=ax2.transAxes,
                fontsize=11, fontweight='bold', verticalalignment='top')
        y_pos -= 0.05
        covered_text = ", ".join(covered_cluster_ids[:10])  # Show first 10
        if len(covered_cluster_ids) > 10:
            covered_text += f"\n... and {len(covered_cluster_ids) - 10} more"
        ax2.text(0.15, y_pos, covered_text, transform=ax2.transAxes,
                fontsize=9, color='green', verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='#E8F5E9', alpha=0.5))
        y_pos -= 0.15
    
    if not_covered_cluster_ids:
        ax2.text(0.1, y_pos, "Not Covered Clusters:", transform=ax2.transAxes,
                fontsize=11, fontweight='bold', verticalalignment='top')
        y_pos -= 0.05
        not_covered_text = ", ".join(not_covered_cluster_ids[:10])  # Show first 10
        if len(not_covered_cluster_ids) > 10:
            not_covered_text += f"\n... and {len(not_covered_cluster_ids) - 10} more"
        ax2.text(0.15, y_pos, not_covered_text, transform=ax2.transAxes,
                fontsize=9, color='gray', verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='#F5F5F5', alpha=0.5))
    
    plt.suptitle('M2 Cluster Coverage by M1 Mega Summary', 
                 fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout(rect=(0, 0, 1, 0.96))
    if output_path:
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    if output_path:
        print(f"   ✓ Cluster coverage chart saved: {output_path}")
