import json, os
from datetime import datetime

# Define input and output folders for articles and summaries
input_dir = "../data/input"
output_dir = "../data/output"

# Loop through all JSON article files in input directory
for file in os.listdir(input_dir):
    if file.endswith(".json"):
        with open(os.path.join(input_dir, file), "r") as f:
            article = json.load(f)

        # Create a fake (mock) summary for demonstration
        summary = f"Mock summary for article: {article['title']}"

        # Build structured output JSON
        output = {
            "id": article["id"],
            "title": article["title"],
            "summary": summary,
            "language": article["language"],
            "processed_at": datetime.utcnow().isoformat()
        }
        
        # Save summarized result into /data/output directory
        output_path = os.path.join(output_dir, f"summary_{article['id']}.json")
        with open(output_path, "w") as out:
            json.dump(output, out, indent=2)

        print(f"Processed {file} → {output_path}")