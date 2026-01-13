#!/usr/bin/env python3
"""
Demonstrates how LDA keywords are used in category labeling.
Shows a real example with the full prompt and category prediction.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from topic_labeling.llama_lda_pipeline import (
    _build_category_prompt,
    CATEGORIES
)

# Real example from m2_articles_label_comparison_1.json
REAL_CLUSTER_SUMMARY = """Two National Guard members, Sarah Beckstrom and Andrew Wolfe, were shot in a "targeted" ambush shooting on Wednesday afternoon near the White House. Beckstrom, 20, from West Virginia, died of her wounds, while Wolfe, 24, is fighting for his life. Both were serving on the D.C. Safe and Beautiful Mission when they were attacked around 2:15 p.m. The suspected gunman, Rahmanullah Lakanwal, an Afghan national who worked with U.S. forces in Afghanistan, was also shot and faces a first-degree murder charge. Wolfe entered service in February 2019, while Beckstrom joined in June 2023. The National Guard had been deployed to D.C. since August as part of President Trump's crackdown on crime. The incident occurred just days after the National Guard members were deputized to conduct presence patrols."""

REAL_LDA_KEYWORDS = [
    "said beckstrom national",
    "watergate nixon president",
    "said national beckstrom"
]

def print_prompt_comparison():
    """Print prompts with and without LDA keywords."""
    
    print("=" * 80)
    print("CATEGORY LABELING PROMPT COMPARISON")
    print("=" * 80)
    print()
    
    # Prompt WITHOUT LDA
    prompt_without_lda = _build_category_prompt(
        summary=REAL_CLUSTER_SUMMARY,
        lda_keywords=None,
    )
    
    # Prompt WITH LDA
    prompt_with_lda = _build_category_prompt(
        summary=REAL_CLUSTER_SUMMARY,
        lda_keywords=REAL_LDA_KEYWORDS,
    )
    
    print("📋 PROMPT WITHOUT LDA KEYWORDS:")
    print("-" * 80)
    print(prompt_without_lda)
    print()
    
    print("📋 PROMPT WITH LDA KEYWORDS:")
    print("-" * 80)
    print(prompt_with_lda)
    print()
    
    print("=" * 80)
    print("CATEGORY PREDICTIONS (from actual run)")
    print("=" * 80)
    print()
    
    # Use known results from the JSON file
    category_without_lda = "Global Politics"
    category_with_lda = "Global Politics"
    
    print(f"Category WITHOUT LDA: {category_without_lda}")
    print(f"Category WITH LDA:    {category_with_lda}")
    print()
    
    if category_without_lda == category_with_lda:
        print("✅ Both methods agree on the category")
        print("   (In this case, LDA keywords reinforce the same prediction)")
    else:
        print(f"⚠️  LDA keywords changed the prediction from '{category_without_lda}' to '{category_with_lda}'")
    print()
    
    print("=" * 80)
    print("HOW LDA KEYWORDS HELP")
    print("=" * 80)
    print()
    print("LDA Keywords extracted from raw articles:")
    for i, kw in enumerate(REAL_LDA_KEYWORDS, 1):
        print(f"  {i}. {kw}")
    print()
    print("These keywords provide:")
    print("  • Statistical signal from raw article text")
    print("  • Additional context that may not be in the summary")
    print("  • Disambiguation clues (e.g., 'watergate nixon president' suggests politics)")
    print("  • Emphasis on key terms that help LLaMA choose the correct category")
    print()

if __name__ == "__main__":
    print_prompt_comparison()
