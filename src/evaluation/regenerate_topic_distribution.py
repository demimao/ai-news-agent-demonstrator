"""
Quick script to regenerate topic distribution chart with topic labels.
Uses existing comparison results without re-running the entire pipeline.
"""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from evaluation.comparison_metrics import analyze_topic_distribution
from evaluation.comparison_visualizations import create_topic_distribution_chart

def main():
    """Regenerate topic distribution chart from existing results."""
    base_dir = Path(__file__).parent.parent.parent
    comparison_file = base_dir / "data" / "output" / "m1_vs_m2_comparison" / "001_m1_vs_m2_comparison.json"
    output_dir = base_dir / "data" / "output" / "m1_vs_m2_comparison" / "visualizations" / "001"
    
    print(f"Loading comparison results from: {comparison_file}")
    with open(comparison_file, 'r', encoding='utf-8') as f:
        comparison_data = json.load(f)
    
    # Extract topic distributions
    m1_dist = comparison_data.get("metrics", {}).get("topic_distribution", {}).get("m1", {})
    m2_dist = comparison_data.get("metrics", {}).get("topic_distribution", {}).get("m2", {})
    
    print(f"  ✓ M1 distribution: {len(m1_dist)} entries")
    print(f"  ✓ M2 distribution: {len(m2_dist)} entries")
    
    # Regenerate chart
    print(f"\nRegenerating topic distribution chart...")
    output_path = output_dir / "topic_distribution.png"
    create_topic_distribution_chart(
        m1_dist=m1_dist,
        m2_dist=m2_dist,
        output_path=output_path,
    )
    
    print(f"\n✓ Chart regenerated: {output_path}")

if __name__ == "__main__":
    main()
