import json
import csv

# Input JSON from topic label evaluation
json_path = r"C:\Users\there\cswspws25\src\topic_label_results.json"

# Output CSV with a clear, unique name
csv_path = r"C:\Users\there\cswspws25\src\topic_label_results_export.csv"

with open(json_path, "r", encoding="utf8") as f:
    data = json.load(f)

with open(csv_path, "w", encoding="utf8", newline="") as f:
    writer = csv.writer(f)

    # Header
    writer.writerow([
        "title",
        "crawler_category",
        "llm_category",
        "llm_secondary_tags",
        "llm_confidence",
        "match"
    ])

    # Rows
    for item in data:
        writer.writerow([
            item.get("title"),
            item.get("crawler_category"),
            item.get("llm_category"),
            ", ".join(item.get("llm_secondary_tags") or []),
            item.get("llm_confidence"),
            item.get("match")
        ])

print(f"CSV created successfully: {csv_path}")
