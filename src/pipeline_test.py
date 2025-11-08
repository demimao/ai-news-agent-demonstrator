import json, os
from datetime import datetime

input_dir = "../data/input"
output_dir = "../data/output"

for file in os.listdir(input_dir):
    if file.endswith(".json"):
        with open(os.path.join(input_dir, file), "r") as f:
            article = json.load(f)

        summary = f"Mock summary for article: {article['title']}"
        output = {
            "id": article["id"],
            "title": article["title"],
            "summary": summary,
            "language": article["language"],
            "processed_at": datetime.utcnow().isoformat()
        }

        output_path = os.path.join(output_dir, f"summary_{article['id']}.json")
        with open(output_path, "w") as out:
            json.dump(output, out, indent=2)

        print(f"Processed {file} → {output_path}")