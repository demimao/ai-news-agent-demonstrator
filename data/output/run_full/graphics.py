import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path
from sklearn.metrics import classification_report

# --------------------------------------------------
# Paths
# --------------------------------------------------

BASE_PATH = Path("data/output/run_full")

CM_NORM_PATH = BASE_PATH / "m2_confusion_matrix_normalized.csv"
CM_COUNTS_PATH = BASE_PATH / "m2_confusion_matrix.csv"
PRED_PATH = BASE_PATH / "m2_predictions_full.csv"
PAIRS_PATH = BASE_PATH / "m2_top_confusion_pairs.csv"

# --------------------------------------------------
# Load data
# --------------------------------------------------

cm_norm = pd.read_csv(CM_NORM_PATH, index_col=0)
cm_counts = pd.read_csv(CM_COUNTS_PATH, index_col=0)
df = pd.read_csv(PRED_PATH)

df["predicted_category"] = df["predicted_category"].fillna("unknown")

CATEGORIES = ["business", "entertainment", "politics", "sport", "tech"]

# ==================================================
# 1) Normalized Confusion Matrix (already requested)
# ==================================================

plt.figure(figsize=(8, 6))
sns.heatmap(
    cm_norm,
    annot=True,
    fmt=".2f",
    cmap="Blues",
    cbar=True
)
plt.xlabel("Predicted category")
plt.ylabel("True category")
plt.title("Normalized Confusion Matrix")
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_confusion_matrix_heatmap.png", dpi=300)
plt.close()

# ==================================================
# 2) Confusion Matrix (Counts)
# ==================================================

plt.figure(figsize=(8, 6))
sns.heatmap(
    cm_counts,
    annot=True,
    fmt="d",
    cbar=True
)
plt.xlabel("Predicted category")
plt.ylabel("True category")
plt.title("Confusion Matrix (Counts)")
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_confusion_matrix_counts_heatmap.png", dpi=300)
plt.close()

# ==================================================
# 3) True vs Predicted Label Distribution
# ==================================================

true_counts = df["true_category"].value_counts()
pred_counts = df["predicted_category"].value_counts()

labels = sorted(set(true_counts.index) | set(pred_counts.index))
true_vals = [true_counts.get(l, 0) for l in labels]
pred_vals = [pred_counts.get(l, 0) for l in labels]

x = range(len(labels))

plt.figure()
plt.bar(x, true_vals)
plt.bar(x, pred_vals, bottom=true_vals)
plt.xticks(x, labels, rotation=45)
plt.xlabel("Category")
plt.ylabel("Count")
plt.title("True vs Predicted Label Distribution")
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_label_distribution.png", dpi=300)
plt.close()

# ==================================================
# 4) Precision, Recall, F1 per Class 
# ==================================================

y_true = df["true_category"].tolist()
y_pred = df["predicted_category"].replace("unknown", "").tolist()

report = classification_report(
    y_true,
    y_pred,
    labels=CATEGORIES,
    output_dict=True,
    zero_division=0
)

precision = [report[c]["precision"] for c in CATEGORIES]
recall = [report[c]["recall"] for c in CATEGORIES]
f1 = [report[c]["f1-score"] for c in CATEGORIES]

x = range(len(CATEGORIES))
width = 0.25

plt.figure(figsize=(8, 6))

plt.bar(
    [i - width for i in x],
    precision,
    width=width,
    label="Precision"
)

plt.bar(
    x,
    recall,
    width=width,
    label="Recall"
)

plt.bar(
    [i + width for i in x],
    f1,
    width=width,
    label="F1"
)

plt.xticks(x, CATEGORIES, rotation=45)
plt.ylabel("Score")
plt.title("Precision, Recall, and F1 per Class")
plt.legend()
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_metrics_per_class.png", dpi=300)
plt.close()

# ==================================================
# 5) Top Confusion Pairs
# ==================================================

pairs = pd.read_csv(PAIRS_PATH).head(10)

pairs["true_category"] = pairs["true_category"].fillna("unknown")
pairs["predicted_category"] = pairs["predicted_category"].fillna("unknown")

pair_labels = (
    pairs["true_category"].astype(str)
    + " → "
    + pairs["predicted_category"].astype(str)
)

plt.figure()
plt.barh(pair_labels, pairs["count"].astype(int))
plt.xlabel("Count")
plt.title("Top Confusion Pairs")
plt.gca().invert_yaxis()
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_top_confusion_pairs.png", dpi=300)
plt.close()


# ==================================================
# 6) Unknown Rate per True Class
# ==================================================

unknown_rate = (
    df.assign(is_unknown=df["predicted_category"] == "unknown")
    .groupby("true_category")["is_unknown"]
    .mean()
)

plt.figure()
plt.bar(unknown_rate.index, unknown_rate.values)
plt.xlabel("True category")
plt.ylabel("Share of unknown predictions")
plt.title("Unknown Prediction Rate per Class")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(BASE_PATH / "m2_unknown_rate_per_class.png", dpi=300)
plt.close()

print("All evaluation plots generated successfully.")
