# M1 vs M2 Comparison System

Comprehensive evaluation and comparison system between:
- **M1**: BART hierarchical summarization (flat mega summary)
- **M2**: LLaMA + clustering + coverage-preserving mega summary

## Overview

This system provides detailed metrics, visualizations, and reports comparing the two summarization approaches to demonstrate the improvements of the M2 method.

## Metrics Evaluated

### 1. Mega Summaries Comparison
- **Topic breadth**: Coverage of different topics
- **Readability**: Sentence length, structure
- **Structure**: Organization and flow
- **Missing vs present topics**: What topics appear/disappear

### 2. Coverage Ratio (Most Important Metric)
- **Definition**: How many input articles are represented in the output
- **Calculation**: Keyword overlap between articles and summary
- **Example**: M1: 8/28 articles (29%) vs M2: 23/28 articles (82%)

### 3. Topic Representation/Distribution
- **Words per topic**: Distribution of content across topics
- **Articles per topic**: How many articles each topic represents
- **Visualization**: M1 shows single block, M2 shows balanced clusters

### 4. Entity Retention
- **Definition**: Named entities (persons, organizations, locations) preserved from input to output
- **Method**: spaCy NER extraction
- **Metric**: Ratio of input entities that appear in summary

### 5. Qualitative Examples
- Side-by-side comparison of M1 and M2 summaries
- Highlights missing topics in M1
- Shows preserved topics in M2

## Usage

### Basic Usage

```bash
python -m evaluation.m1_vs_m2_comparison \
    --input_file data/input/llm_judge_eval/batch_001.json \
    --batch_id 001 \
    --output_dir data/output/m1_vs_m2_comparison
```

### Options

- `--input_file`: Path to JSON file with articles
- `--batch_id`: Batch identifier (e.g., '001')
- `--output_dir`: Output directory (default: `data/output/m1_vs_m2_comparison`)
- `--no-visualizations`: Skip visualization generation (faster, but no charts)

## Batch Size Recommendations

### Why 30 Articles is Sufficient for Comparison

**30 articles is an excellent choice for comparison evaluation** and provides several advantages:

#### Advantages of 30 Articles

1. **Coverage Ratio Calculation**
   - Provides clear, interpretable metrics (e.g., M1: 8/30 = 27% vs M2: 24/30 = 80%)
   - Large enough to show meaningful differences between methods
   - Small enough to easily understand and explain to stakeholders

2. **Clustering Demonstration**
   - Produces 3-6 clusters, which is ideal for visualization
   - Clearly demonstrates the difference between M1 (single block) and M2 (clustered topics)
   - Shows balanced topic distribution without overwhelming complexity

3. **Entity Retention Analysis**
   - Contains enough named entities (persons, organizations, locations) for meaningful comparison
   - Provides sufficient data to calculate retention ratios accurately
   - Shows clear differences in entity preservation between methods

4. **Topic Distribution Visualization**
   - Clear visual contrast: M1 shows single dominant topic vs M2 shows multiple balanced topics
   - Easy to understand in presentations
   - Demonstrates clustering effectiveness without information overload

5. **Processing Efficiency**
   - Faster processing time for testing and iteration
   - Lower computational requirements
   - Quick turnaround for demonstrations and client presentations

6. **Presentation Clarity**
   - Easier to explain metrics and results
   - More digestible for non-technical stakeholders
   - Visualizations remain clear and uncluttered

#### Batch Size Guidelines

| Batch Size | Use Case | Advantages | Considerations |
|------------|----------|------------|----------------|
| **20-30 articles** | **Initial testing, demos, client presentations** | Fast, clear metrics, easy to explain | May produce fewer clusters (2-4) |
| **50-100 articles** | Robust evaluation, stronger statistical claims | More clusters, better coverage analysis | Longer processing time |
| **100+ articles** | Production evaluation, comprehensive analysis | Most robust, catches edge cases | Requires more computational resources |

#### Recommendation for Your Use Case

**30 articles is ideal if you want to:**
- Demonstrate the concept to clients effectively
- Show clear differences between M1 and M2 methods
- Generate clean, understandable visualizations
- Calculate all key metrics accurately
- Keep processing time reasonable for iterations

**The comparison will still clearly show:**
- Coverage ratio improvements (e.g., 27% → 80%)
- Entity retention differences
- Topic distribution contrast (single block vs clusters)
- Qualitative differences in summary quality

**Consider larger batches (50-100) if:**
- You need more robust statistical validation
- You want to test edge cases
- You're preparing for production deployment
- You have sufficient computational resources

**Note:** You can always run additional comparisons with larger batches later. Starting with 30 articles is perfect for initial evaluation and client demonstrations.

## Output Files

### JSON Results
- `{batch_id}_m1_vs_m2_comparison.json`: Complete comparison data
- `{batch_id}_summaries_only.json`: Just the summaries for easy access

### Visualizations (in `visualizations/{batch_id}/`)
- `coverage_ratio.png`: Bar chart comparing coverage
- `entity_retention.png`: Entity retention comparison
- `topic_distribution.png`: Topic distribution visualization
- `qualitative_comparison.png`: Side-by-side summary comparison

## Output Structure

```json
{
  "comparison_metadata": {
    "batch_id": "001",
    "timestamp": "2024-01-15T10:30:00",
    "m1_method": "BART Hierarchical Summarization",
    "m2_method": "LLaMA + Clustering + Mega Summary"
  },
  "m1_results": {
    "method": "M1_BART",
    "mega_summary": "...",
    "processing_time": 45.2,
    "summary_length": 1234,
    "summary_words": 180
  },
  "m2_results": {
    "method": "M2_LLaMA_Clustering",
    "mega_summary": "...",
    "cluster_summaries": {...},
    "cluster_count": 8,
    "total_articles": 28
  },
  "metrics": {
    "coverage_ratio": {
      "m1": 0.29,
      "m2": 0.82,
      "improvement": 0.53
    },
    "entity_retention": {
      "m1": 0.45,
      "m2": 0.78,
      "improvement": 0.33,
      "input_entities_count": 150,
      "m1_entities_count": 68,
      "m2_entities_count": 117
    },
    "topic_distribution": {
      "m1": {...},
      "m2": {...}
    },
    "readability": {...},
    "summary_stats": {...}
  },
  "summary": {
    "coverage_improvement": "+53.0%",
    "entity_retention_improvement": "+33.0%",
    "m2_cluster_count": 8,
    "m2_total_articles": 28
  }
}
```

## Dependencies

### Required
- `matplotlib`: For visualizations
- `spacy`: For entity extraction (optional but recommended)
- `numpy`: For numerical operations

### Installing spaCy Model

For entity extraction, install the English model:

```bash
python -m spacy download en_core_web_sm
```

## Example Workflow

1. **Run comparison**:
   ```bash
   python -m evaluation.m1_vs_m2_comparison \
       --input_file data/input/llm_judge_eval/batch_001.json \
       --batch_id 001
   ```

2. **Review results**:
   - Check JSON files for detailed metrics
   - View visualizations in `visualizations/001/`
   - Use qualitative comparison for presentations

3. **Generate reports**:
   - Use the JSON data to create custom reports
   - Include visualizations in presentations
   - Highlight key improvements (coverage, entity retention)

## Key Metrics for Client Presentations

### Most Impactful Slides

1. **Coverage Ratio** (Strongest slide)
   - Shows dramatic improvement: M1 ~29% vs M2 ~82%
   - Answers: "Does the system cover more input news?"

2. **Topic Distribution**
   - M1: Single dominant topic, smaller topics vanish
   - M2: Balanced per-cluster representation
   - Answers: "Does clustering actually help?"

3. **Entity Retention**
   - Shows information preservation, not just fluency
   - Answers: "Are important details preserved?"

4. **Qualitative Example**
   - Side-by-side comparison makes improvement obvious
   - Highlights missing topics in M1
   - Shows preserved topics in M2

## Troubleshooting

### spaCy Model Not Found
If you see warnings about spaCy model:
```bash
python -m spacy download en_core_web_sm
```

### Visualization Errors
If visualizations fail, you can skip them:
```bash
--no-visualizations
```

The comparison will still work, just without charts.

### Memory Issues
For very large batches, consider:
- Processing smaller batches
- Using `--no-visualizations` to reduce memory usage
- Ensuring Ollama has enough resources for M2 pipeline

## Notes

- M1 uses BART hierarchical summarization (existing code)
- M2 uses the full LLaMA + clustering pipeline
- Both methods process the same input articles for fair comparison
- All metrics are calculated automatically
- Visualizations are generated automatically (unless disabled)
