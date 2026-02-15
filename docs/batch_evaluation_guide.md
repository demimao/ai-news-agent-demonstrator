# Batch Evaluation Scripts Guide

## Overview

The batch evaluation scripts allow you to evaluate cluster and mega summaries offline by processing JSON files from the `data/input/eval/` directory and writing results to `data/output/eval/`. These scripts use the same evaluation logic as the API endpoints (`/evaluate_cluster` and `/evaluate_mega`) but work directly with files instead of HTTP requests.

## Prerequisites

### Required: Ollama Service and Models

The evaluation scripts require **Ollama** to be running locally with specific LLM models installed. The scripts use three judge models (qwen, mistral, gemma) to evaluate summaries.

**Before running evaluations, ensure:**

1. **Ollama is installed** - Download from https://ollama.com
2. **Ollama service is running** on `http://localhost:11434`
3. **Required models are pulled** (see below)

### Step 1: Start Ollama Service

**Option A: Using the Ollama Desktop App**
- Open the Ollama app (if installed)
- It should start automatically on port 11434

**Option B: Using Command Line**
```bash
ollama serve
```
Keep this terminal open — Ollama runs in the foreground.

**Verify Ollama is running:**
```bash
curl http://localhost:11434/api/tags
```
Should return JSON with available models. If you get a connection error, Ollama isn't running.

### Step 2: Pull Required Models

The evaluation scripts need three specific models. Pull them in a new terminal:

```bash
# Pull Qwen model (for qwen judge)
ollama pull qwen2.5:7b-instruct

# Pull Mistral model (for mistral judge)
ollama pull mistral:7b-instruct

# Pull Gemma model (for gemma judge)
ollama pull gemma2:9b
```

**Note:** This may take a while as models are several GB each.

**Verify models are available:**
```bash
ollama list
```

You should see all three models listed:
- `qwen2.5:7b-instruct`
- `mistral:7b-instruct`
- `gemma2:9b`

### Troubleshooting: Ollama Connection Issues

**If evaluations fail with fallback scores (all 3.0):**

Check the error messages in the result file. Common issues:

1. **404 Error: `Not Found for url: http://localhost:11434/api/chat`**
   - **Cause:** Ollama is not running
   - **Solution:** Start Ollama (`ollama serve` or open Ollama app)

2. **Model not found errors**
   - **Cause:** Required models are not pulled
   - **Solution:** Pull the models using `ollama pull` commands above

3. **Connection refused**
   - **Cause:** Ollama is running on a different port or not accessible
   - **Solution:** Check `OLLAMA_BASE_URL` environment variable (default: `http://localhost:11434`)

**Quick restart script:**
```bash
# Use the provided restart script
./restart_ollama.sh

# Then verify
curl http://localhost:11434/api/tags
```

**Environment Variables:**
You can customize Ollama settings via environment variables:
```bash
export OLLAMA_BASE_URL="http://localhost:11434"  # Default
export OLLAMA_QWEN_MODEL="qwen2.5:7b-instruct"    # Default
export OLLAMA_MISTRAL_MODEL="mistral:7b-instruct" # Default
export OLLAMA_GEMMA_MODEL="gemma2:9b"            # Default
```

## Scripts

- **`src/evaluation/evaluate_cluster_batch.py`** - Evaluates cluster summaries against source articles
- **`src/evaluation/evaluate_mega_batch.py`** - Evaluates mega summaries against cluster summaries

## Directory Structure

```
data/
  input/
    eval/
      cluster_*.json    # Cluster evaluation input files
      mega_*.json       # Mega evaluation input files
  output/
    eval/
      cluster_*_result.json    # Cluster evaluation results
      mega_*_result.json        # Mega evaluation results
```

## Input Format

### Cluster Evaluation Input (`cluster_*.json`)

```json
{
  "cluster_summary": "The summary text to evaluate...",
  "source_articles": [
    "First article text...",
    "Second article text...",
    "Third article text..."
  ],
  "cluster_id": "optional-cluster-id",
  "category": "optional-category",
  "article_ids": ["article_id_1", "article_id_2"],
  "evaluate_tone": false,
  "evaluate_style": false,
  "drop_fallbacks": true
}
```

**Required Fields:**
- `cluster_summary` (string): The cluster summary text to evaluate
- `source_articles` (array of strings): List of source article texts (minimum 1 article)

**Optional Fields:**
- `cluster_id` (string): Cluster identifier for tracking
- `category` (string): Category name
- `article_ids` (array of strings): Article IDs corresponding to source_articles
- `evaluate_tone` (boolean): Whether to evaluate tone metric (default: false)
- `evaluate_style` (boolean): Whether to evaluate style metric (default: false)
- `drop_fallbacks` (boolean): Exclude fallback judges from aggregation (default: true)

### Mega Evaluation Input (`mega_*.json`)

```json
{
  "mega_summary": "The mega summary text to evaluate...",
  "cluster_summaries": {
    "cluster_1": "Summary text for cluster 1...",
    "cluster_2": "Summary text for cluster 2...",
    "cluster_3": "Summary text for cluster 3..."
  },
  "cluster_article_ids": {
    "cluster_1": ["article_id_1", "article_id_2"],
    "cluster_2": ["article_id_3"]
  },
  "evaluate_tone": false,
  "evaluate_style": false,
  "drop_fallbacks": true
}
```

**Required Fields:**
- `mega_summary` (string): The mega summary text to evaluate
- `cluster_summaries` (object): Dictionary mapping cluster_id to summary text (minimum 1 cluster)

**Optional Fields:**
- `cluster_article_ids` (object): Dictionary mapping cluster_id to list of article IDs
- `evaluate_tone` (boolean): Whether to evaluate tone metric (default: false)
- `evaluate_style` (boolean): Whether to evaluate style metric (default: false)
- `drop_fallbacks` (boolean): Exclude fallback judges from aggregation (default: true)

## Output Format

The output files contain the same structure as the API endpoint responses:

- **`request_id`**: Auto-generated ID based on filename and timestamp
- **`status`**: Overall evaluation status ("success", "partial", or "fallback")
- **`num_judges_used`**: Number of judges successfully used (0-3)
- **`scores`**: Aggregated scores for 4 standard metrics (coherence, consistency, relevance, fluency)
- **`tone_score`**: Optional tone score (if evaluate_tone=true)
- **`style_score`**: Optional style score (if evaluate_style=true)
- **`individual_results`**: Per-judge results from all 3 models (qwen, mistral, gemma)
- **`error_reasons`**: List of errors if any judges failed
- **`processed_at`**: ISO timestamp of processing

## Usage

### Process All Files

**Cluster evaluations:**
```bash
python src/evaluation/evaluate_cluster_batch.py --all
```

**Mega evaluations:**
```bash
python src/evaluation/evaluate_mega_batch.py --all
```

### Process a Specific File

**Cluster evaluation:**
```bash
python src/evaluation/evaluate_cluster_batch.py --file cluster_example.json
```

**Mega evaluation:**
```bash
python src/evaluation/evaluate_mega_batch.py --file mega_example.json
```

## Evaluation Metrics

### Standard Metrics (Always Evaluated)

All evaluations include 4 standard metrics on a 1-5 scale:

1. **Coherence**: Logical flow and structure
2. **Consistency**: Factual consistency with source material
3. **Relevance**: Relevance to source articles/clusters
4. **Fluency**: Language quality and readability

### Optional Metrics

When enabled via `evaluate_tone` or `evaluate_style`:

5. **Tone**: Editorial tone appropriateness (1-5 scale)
6. **Style**: Writing style appropriateness (1-5 scale)

These optional metrics are evaluated independently and do not affect the standard metrics.

## How It Works

1. **Input Reading**: Scripts read JSON files from `data/input/eval/`
2. **Validation**: Input format is validated (required fields, non-empty values)
3. **Evaluation**: All 3 LLM judges (qwen, mistral, gemma) evaluate the summary
4. **Aggregation**: Scores are aggregated across successful judges
5. **Output Writing**: Results are written to `data/output/eval/` with `_result.json` suffix

## Example Workflow

1. **Prepare input file:**
   ```bash
   # Create data/input/eval/cluster_example.json with your data
   ```

2. **Run evaluation:**
   ```bash
   python src/evaluation/evaluate_cluster_batch.py --file cluster_example.json
   ```

3. **Check results:**
   ```bash
   # Results are in data/output/eval/cluster_example_result.json
   cat data/output/eval/cluster_example_result.json
   ```

## Error Handling

- Scripts continue processing even if individual files fail
- Failed evaluations are logged with error messages
- A summary report shows successful vs failed evaluations
- Exit code is 1 if any files failed, 0 if all succeeded

## Notes

- The scripts automatically create the output directory if it doesn't exist
- Request IDs are auto-generated from filename and timestamp
- All 3 judges (qwen, mistral, gemma) are always used
- If all judges fail, fallback scores (3.0 for all metrics) are used
- Empty articles/summaries are filtered out automatically

## Troubleshooting

### File and Input Issues

**No files found:**
- Ensure files are in `data/input/eval/` directory
- Check filename pattern: `cluster_*.json` or `mega_*.json`

**Evaluation fails:**
- Verify required fields are present and non-empty
- Check that source articles/cluster summaries are valid text
- Review error messages in the output for details

**Missing output directory:**
- Scripts create the directory automatically, but ensure you have write permissions

### Ollama and Model Issues

**All evaluations return fallback scores (3.0 for all metrics):**
- Check the `error` field in `individual_results` in the output JSON
- Most common cause: Ollama is not running or models are not available
- See "Prerequisites" section above for setup instructions

**Specific model errors:**
- If one model fails but others succeed, check if that specific model is pulled
- Example: `qwen` fails → verify `qwen2.5:7b-instruct` is available with `ollama list`

**Performance issues:**
- Evaluation can be slow (each judge call takes time)
- All 3 judges run sequentially, so expect 10-30 seconds per evaluation
- For batch processing, consider running evaluations in parallel if needed
