# 1. Create and activate a virtual environment
```bash
python -m venv .venv
.venv\Scripts\activate
```
---
# 2. Install all required packages

The project requires sentence-transformers, numpy, scikit-learn, and other dependencies.

Install everything from requirements:
```bash
pip install -r requirements.txt
```
If for some reason sentence-transformers is missing, install it manually:
```bash
pip install sentence-transformers
```
---
# 3. Ensure your PYTHONPATH is set correctly

```bash
$env:PYTHONPATH = "$PWD/src"
```
You must run this every time you open a new terminal, unless you add it permanently.

---
# 4. Run the embedding pipeline
From the project root directory:
```bash
python -m clustering.generate_article_embeddings
```
This script will:
- load all articles from
`src/m2_articles_1.json` and `src/m2_articles_2.json`
- extract text from the field "body"
- chunk long articles
- compute SBERT embeddings via encode()
- mean-pool chunks into a single vector per article
- store results in:
```bash
data/article_embeddings.json
```
You should see logs like:
```bash
Loaded 78 articles
Processed 1/78 articles
Processed 11/78 articles
...
Done! Saved embeddings to: data/article_embeddings.json
```
---
# 5. Expected output
A new file:
```bash
data/article_embeddings.json
```
This contains a list of objects:
```bash
{
  "id": "...",
  "title": "...",
  "embedding": [384-dimensional vector]
}
```