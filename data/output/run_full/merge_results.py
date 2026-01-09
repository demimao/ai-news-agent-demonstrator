import json
import pandas as pd
from pathlib import Path

base_path = Path("data/output/run_full")

all_records = []

for i in range(1, 51):
    file_path = base_path / f"test_kaggle_results_{i}.json"
    with open(file_path, "r", encoding="utf-8") as f:
        records = json.load(f)
        all_records.extend(records)

df = pd.DataFrame(all_records)

df.to_csv(base_path / "m2_predictions_full.csv", index=False)

print(f"Total number of articles: {len(df)}")

print(df.head(3))
print(df.columns)
print(df["true_category"].value_counts())
print(df["predicted_category"].value_counts())

