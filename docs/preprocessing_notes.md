# Preprocessing Notes

## Overview
This document outlines the purpose, structure, and functionality of the preprocessing components used in the LLM data pipeline. It explains each module, describes expected inputs and outputs, and provides notes on testing, limitations, and extensibility.

---

## Preprocessing Pipeline Components
The preprocessing step prepares raw article data for further processing such as summarization or embedding. It consists of four core functions:

### 1. `clean_text()`
Removes HTML markup, scripts, and excessive spacing from text. Uses BeautifulSoup to strip tags and normalize whitespace.

**Input:** Raw HTML string.

**Output:** Clean plain text.

**Notes:**
- Handles malformed HTML gracefully.
- Removes repeated spaces and newlines.
- Strips JavaScript and style tags.

---

### 2. `detect_language()`
Detects the primary language of a text using `langdetect`.

**Input:** Any text string.

**Output:** ISO language code (e.g., "en", "de").

**Notes:**
- Short or noisy texts can lead to unstable predictions.
- Best used on cleaned text.

---

### 3. `translate_text()`
Placeholder for MarianMT-based translation between German and English.

**Input:** Text + target language.

**Output:** Translated text (placeholder implementation returns unchanged text).

**Notes:**
- Placeholder should be replaced once model weights are available.
- Error handling included for unsupported target languages.

---

### 4. `preprocess_article()`
Runs all preprocessing steps for a single news article.

**Input:** Dictionary containing fields such as `title`, `body`, `language`.

**Output:** Processed article dict with normalized fields.

**Notes:**
- Missing keys are handled safely.
- Performs cleaning before language detection.

---

## Directory Structure
```
src/preprocessing/
    cleaner.py
    language_detection.py
    translator.py
    preprocess_article.py
    __init__.py
```

---

## Data Examples
### Sample Input JSON (`data/input/example_article.json`)
Contains raw HTML, inconsistent spacing, and possibly mixed-language content.

### Sample Output JSON (`data/output/output_example.json`)
Contains cleaned text, detected language, and placeholders for translation.

---

## Testing Notes
The preprocessing system is covered by unit tests located in:
```
tests/
    test_cleaner.py
    test_language_detect.py
    test_preprocessing.py
    test_preprocess_article.py
    test_preprocessing_pipeline.py
    test_translate.py
```

**Test Coverage Includes:**
- HTML removal
- Spacing normalization
- Language detection
- Translation placeholder
- End-to-end pipeline

**Recommended Additional Tests:**
- Edge cases (empty input, missing keys)
- Invalid language detection inputs
- More robust translation error handling

---

## Limitations & Future Work
- MarianMT translation is currently a placeholder.
- Language detection may fail on very short texts.
- Preprocessing flow may require adjustment for multilingual documents.

---

## Integration
This module is prepared for integration with the summarization pipeline. Use `run_preprocessing.py` to process batch JSON input and generate output files.
