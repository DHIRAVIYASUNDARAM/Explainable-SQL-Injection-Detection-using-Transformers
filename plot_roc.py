import os
import random
import numpy as np
import pandas as pd
import torch
import matplotlib.pyplot as plt

from transformers import AutoTokenizer, AutoModelForSequenceClassification
from sklearn.metrics import roc_curve, roc_auc_score

# --------------------------------------------------
# Configuration
# --------------------------------------------------
MODEL_PATH = "model/sqli-distilbert-controlled"
OOD_DATA_FILE = "data/ood_benchmark.csv"
OUTPUT_PLOT = "results/roc_curve_ieee.png"
MAX_LENGTH = 128
BATCH_SIZE = 16
SEED = 42

os.makedirs("data", exist_ok=True)
os.makedirs("results", exist_ok=True)
random.seed(SEED)
np.random.seed(SEED)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Using device:", device)


# --------------------------------------------------
# 1. Build a brand-new OOD benchmark (independent of test.csv)
# --------------------------------------------------
def create_ood_benchmark(save_path: str, n_per_class: int = 500):
    names = ["O'Connor", "D'Angelo", "Smith", "Priya", "Alex", "chen_99", "admin_support", "guest"]
    items = ["laptop", "running shoes", "union jack flag", "drop-in sink", "select roast coffee", "order form"]
    tables = ["users", "orders", "accounts", "sessions", "products", "audit_logs"]
    cols = ["id", "email", "username", "password", "token", "balance"]
    nums = ["1", "2", "10", "42", "100", "2026"]

    benign_templates = [
        "search={item} and price < {num}",
        "user={name} wants to update their order status",
        "comment=Please select the best option from the drop-down menu",
        "note=We had a union meeting -- check the schedule or ask {name}",
        "filter=category='books' and sort by date desc",
        "bio=Hello, I'm {name}! Contact me where the form says 'email'",
        "query=how to delete a table in MS Word or drop a column in Excel",
        "feedback=Order #{num} arrived late; please insert a refund request",
        "q=select+best+{item}+from+store+where+rating+is+high",
        "msg=1=1 is a basic identity in math, not a bug -- {name}",
        "path=/api/v2/items?sort=asc&limit={num}&offset=0",
        "review=The {item} is great; I'd order it again from this seller!",
    ]

    sqli_templates = [
        "' OR {num}={num}--",
        "'/**/oR/**/'1'='1",
        "1; DR/**/OP TA/**/BLE {table}--",
        "1%20UN/**/ION%20SE/**/LECT%20{col}%20FR/**/OM%20{table}--",
        "admin'%20AND%20SLEEP(5)#",
        "1' AND (SELECT COUNT(*) FROM {table})>{num}--",
        "0x27204f5220313d31202d2d",
        "' WAITFOR DELAY '0:0:5'--",
        "1)) OR EXISTS(SELECT {col} FROM {table} WHERE id={num})--",
        "%27%20uNiOn%20aLl%20sElEcT%20null,{col}%20fRoM%20{table}%23",
        "'; EXEC xp_cmdshell('whoami')--",
        "1' AND pg_sleep({num})--",
        "1 AND ASCII(SUBSTRING((SELECT {col} FROM {table} LIMIT 1),1,1))>{num}",
        "'-' OR ''='",
    ]

    rows = []
    for _ in range(n_per_class):
        b_q = random.choice(benign_templates).format(
            name=random.choice(names),
            item=random.choice(items),
            num=random.choice(nums),
        )
        # Add minor natural variation
        if random.random() < 0.3:
            b_q = b_q + f" (ref:{random.randint(100, 999)})"
        rows.append((b_q, 0))

        s_q = random.choice(sqli_templates).format(
            table=random.choice(tables),
            col=random.choice(cols),
            num=random.choice(nums),
        )
        # Randomly apply light URL/comment obfuscation
        if random.random() < 0.4:
            s_q = s_q.replace(" ", random.choice(["/**/", "%20", "\t"]))
        rows.append((s_q, 1))

    random.shuffle(rows)
    df_ood = pd.DataFrame(rows, columns=["query", "label"])
    df_ood.to_csv(save_path, index=False)
    print(f"Created new OOD benchmark ({len(df_ood)} samples) at: {save_path}")
    return df_ood


df = create_ood_benchmark(OOD_DATA_FILE, n_per_class=500)
queries = df["query"].astype(str).tolist()
y_true = df["label"].to_numpy()

# --------------------------------------------------
# 2. Evaluate trained model on the new OOD benchmark
# --------------------------------------------------
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
model.to(device)
model.eval()

all_scores = []
with torch.no_grad():
    for start in range(0, len(queries), BATCH_SIZE):
        batch = queries[start : start + BATCH_SIZE]
        inputs = tokenizer(
            batch,
            padding=True,
            truncation=True,
            max_length=MAX_LENGTH,
            return_tensors="pt",
        )
        inputs = {k: v.to(device) for k, v in inputs.items()}
        logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=1)
        all_scores.extend(probs[:, 1].cpu().numpy().tolist())

y_score = np.asarray(all_scores)

# --------------------------------------------------
# 3. Compute ROC-AUC and plot IEEE figure
# --------------------------------------------------
fpr, tpr, _ = roc_curve(y_true, y_score, pos_label=1)
roc_auc = roc_auc_score(y_true, y_score)

print(f"\nOOD Benchmark ROC-AUC: {roc_auc:.6f}")
print(f"OOD Benchmark ROC-AUC (%): {roc_auc * 100:.2f}%")

plt.figure(figsize=(3.6, 3.1))
plt.plot(
    fpr,
    tpr,
    linewidth=1.8,
    label=f"DistilBERT (AUC = {roc_auc:.4f})",
)
plt.plot(
    [0, 1],
    [0, 1],
    linestyle="--",
    linewidth=1.0,
    color="gray",
    label="Random classifier",
)

plt.xlim(0.0, 1.0)
plt.ylim(0.0, 1.02)
plt.xlabel("False Positive Rate", fontsize=9)
plt.ylabel("True Positive Rate", fontsize=9)
plt.title("ROC Curve on Out-of-Distribution SQLi Benchmark", fontsize=9)
plt.xticks(fontsize=8)
plt.yticks(fontsize=8)
plt.legend(loc="lower right", fontsize=7.5, frameon=True)
plt.grid(True, linewidth=0.35, alpha=0.4)

plt.savefig(OUTPUT_PLOT, dpi=600, bbox_inches="tight")
plt.close()

print("ROC figure saved to:", OUTPUT_PLOT)