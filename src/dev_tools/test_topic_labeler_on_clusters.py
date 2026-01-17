#!/usr/bin/env python3
"""
Test topic labeling on clusters from 001_mega_summary.json
Regenerates topic labels to verify the topic labeler still works.
"""

import json
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from topic_labeling.llama_topic_labeler import generate_cluster_topic_label

def main():
    # Load the mega summary file
    input_file = Path(__file__).parent.parent.parent / "data" / "output" / "llm_judge_eval" / "001_mega_summary.json"
    
    print("=" * 80)
    print("TESTING TOPIC LABELER ON CLUSTERS FROM 001_mega_summary.json")
    print("=" * 80)
    print()
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    cluster_summaries = data.get('cluster_summaries', {})
    print(f"Found {len(cluster_summaries)} clusters to process\n")
    
    results = []
    
    for cluster_key, cluster_data in sorted(cluster_summaries.items()):
        cluster_id = cluster_key.replace('cluster_', '')
        existing_label = cluster_data.get('topic_label', '')
        summary = cluster_data.get('summary', '')
        category = cluster_data.get('category', '')
        article_count = cluster_data.get('article_count', 0)
        
        print(f"📋 {cluster_key.upper()}:")
        print(f"   Category: {category}")
        print(f"   Articles: {article_count}")
        print(f"   Existing Label: '{existing_label}'")
        print(f"   Summary length: {len(summary)} chars")
        print(f"   Generating new topic label...")
        
        try:
            new_label = generate_cluster_topic_label(
                cluster_summary=summary,
                max_words=4,
            )
            
            match = "✅ MATCH" if new_label.lower() == existing_label.lower() else "⚠️  DIFFERENT"
            
            print(f"   New Label: '{new_label}'")
            print(f"   {match}")
            print()
            
            results.append({
                "cluster_id": cluster_id,
                "cluster_key": cluster_key,
                "category": category,
                "article_count": article_count,
                "existing_label": existing_label,
                "new_label": new_label,
                "match": new_label.lower() == existing_label.lower(),
                "status": "success"
            })
            
        except Exception as e:
            print(f"   ❌ ERROR: {e}")
            print()
            results.append({
                "cluster_id": cluster_id,
                "cluster_key": cluster_key,
                "category": category,
                "article_count": article_count,
                "existing_label": existing_label,
                "new_label": None,
                "error": str(e),
                "status": "error"
            })
    
    # Summary
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print()
    
    successful = [r for r in results if r.get('status') == 'success']
    errors = [r for r in results if r.get('status') == 'error']
    matches = [r for r in successful if r.get('match')]
    
    print(f"✅ Successfully labeled: {len(successful)}/{len(results)}")
    print(f"❌ Errors: {len(errors)}/{len(results)}")
    print(f"🎯 Exact matches: {len(matches)}/{len(successful)}")
    print()
    
    if errors:
        print("Errors:")
        for r in errors:
            print(f"  - {r['cluster_key']}: {r.get('error', 'Unknown')}")
        print()
    
    if successful:
        print("Label Comparisons:")
        for r in successful:
            match_icon = "✅" if r['match'] else "⚠️"
            print(f"  {match_icon} {r['cluster_key']}:")
            print(f"     Existing: '{r['existing_label']}'")
            print(f"     New:      '{r['new_label']}'")
        print()
    
    # Save results (but not in llm_judge_eval directory)
    output_file = Path(__file__).parent.parent.parent / "data" / "output" / "topic_labeler_test_results.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump({
            "test_file": str(input_file),
            "total_clusters": len(results),
            "successful": len(successful),
            "errors": len(errors),
            "exact_matches": len(matches),
            "results": results
        }, f, indent=2, ensure_ascii=False)
    
    print(f"📄 Results saved to: {output_file}")
    print()
    
    if len(successful) == len(results):
        print("✅ Topic labeling is working correctly!")
        return 0
    else:
        print("⚠️  Some clusters failed to generate labels")
        return 1

if __name__ == "__main__":
    sys.exit(main())
