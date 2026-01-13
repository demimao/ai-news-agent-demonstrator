# Real Example: Category Labeling with LDA Keywords

This document shows a real example of how LDA keywords are used in category labeling, demonstrating the complete prompt and category prediction.

## Real Cluster Example

**Cluster Summary:**
> Two National Guard members, Sarah Beckstrom and Andrew Wolfe, were shot in a "targeted" ambush shooting on Wednesday afternoon near the White House. Beckstrom, 20, from West Virginia, died of her wounds, while Wolfe, 24, is fighting for his life. Both were serving on the D.C. Safe and Beautiful Mission when they were attacked around 2:15 p.m. The suspected gunman, Rahmanullah Lakanwal, an Afghan national who worked with U.S. forces in Afghanistan, was also shot and faces a first-degree murder charge. Wolfe entered service in February 2019, while Beckstrom joined in June 2023. The National Guard had been deployed to D.C. since August as part of President Trump's crackdown on crime. The incident occurred just days after the National Guard members were deputized to conduct presence patrols.

**LDA Keywords (extracted from raw articles):**
- `said beckstrom national`
- `watergate nixon president`
- `said national beckstrom`

---

## Prompt WITHOUT LDA Keywords

```
You are a news editor categorizing a news topic.
Choose the SINGLE best category from the list below.
Do NOT create new categories.
Return ONLY the category name, exactly as written.

CATEGORIES:
- Global Politics
- Economics
- Sports
- Events
- General News

CLUSTER SUMMARY:
Two National Guard members, Sarah Beckstrom and Andrew Wolfe, were shot in a "targeted" ambush shooting on Wednesday afternoon near the White House. Beckstrom, 20, from West Virginia, died of her wounds, while Wolfe, 24, is fighting for his life. Both were serving on the D.C. Safe and Beautiful Mission when they were attacked around 2:15 p.m. The suspected gunman, Rahmanullah Lakanwal, an Afghan national who worked with U.S. forces in Afghanistan, was also shot and faces a first-degree murder charge. Wolfe entered service in February 2019, while Beckstrom joined in June 2023. The National Guard had been deployed to D.C. since August as part of President Trump's crackdown on crime. The incident occurred just days after the National Guard members were deputized to conduct presence patrols.

CATEGORY:
```

**Predicted Category:** `Global Politics`

---

Prompt WITH LDA Keywords

```
You are a news editor categorizing a news topic.
Choose the SINGLE best category from the list below.
Do NOT create new categories.
Return ONLY the category name, exactly as written.

CATEGORIES:
- Global Politics
- Economics
- Sports
- Events
- General News

CLUSTER SUMMARY:
Two National Guard members, Sarah Beckstrom and Andrew Wolfe, were shot in a "targeted" ambush shooting on Wednesday afternoon near the White House. Beckstrom, 20, from West Virginia, died of her wounds, while Wolfe, 24, is fighting for his life. Both were serving on the D.C. Safe and Beautiful Mission when they were attacked around 2:15 p.m. The suspected gunman, Rahmanullah Lakanwal, an Afghan naational who worked with U.S. forces in Afghanistan, was also shot and faces a first-degree murder charge. Wolfe entered service in February 2019, while Beckstrom joined in June 2023. The National Guard had been deployed to D.C. since August as part of President Trump's crackdown on crime. The incident occurred just days after the National Guard members were deputized to conduct presence patrols.

LDA KEYWORDS:
said beckstrom national, watergate nixon president, said national beckstrom

CATEGORY:
```

Predicted Category: `Global Politics`

---

## How LDA Keywords Help


In this example, both methods predicted the same category (`Global Politics`), but the LDA keywords provide:

1. **Statistical Signal**: The keywords `watergate nixon president` provide strong political context that reinforces the category choice
2. **Additional Context**: Keywords extracted from raw articles may capture nuances not fully represented in the summary
3. **Disambiguation**: When summaries are ambiguous, LDA keywords can tip the balance toward the correct category
4. **Emphasis**: Key terms from the raw text are highlighted, helping LLaMA focus on the most relevant signals

### When LDA Makes a Difference

LDA keywords are particularly helpful when:
- The summary is ambiguous between categories
- Business/legal terms in entertainment articles might suggest "Economics" 
- Political/governance terms in sports articles might suggest "Global Politics"
- The raw articles contain stronger signals than what made it into the summary

---

## Running the Example

To generate this example yourself:

```bash
python src/dev_tools/show_lda_category_example.py
```

This script shows the prompts and demonstrates how LDA keywords are integrated into the category labeling pipeline.
