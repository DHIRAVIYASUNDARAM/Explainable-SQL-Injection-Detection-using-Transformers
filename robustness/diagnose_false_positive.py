
from pathlib import Path

import pandas as pd
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
)

QUERY = (
    'INSERT INTO airport (ident, type, name, latitude_deg, '
    'longitude_deg) VALUES ("60B", "heliport", '
    '"Wilson Medical Center Heliport", '
    '36.06010055541992, 31.434681)'
)

MODEL_PATHS = {
    "Baseline": "model/sqli-distilbert",
    "Controlled": "model/sqli-distilbert-controlled",
    "Robust": "model/sqli-distilbert-robust",
    "Robust V2": "model/sqli-distilbert-robust-v2",
}

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("=" * 65)
print("FALSE POSITIVE DIAGNOSTIC")
print("=" * 65)
print("\nQuery:")
print(QUERY)
print("\nDataset label: Normal (0)")

for model_name, model_path in MODEL_PATHS.items():
    if not (Path(model_path) / "config.json").exists():
        print(f"\n{model_name}: Model not found at {model_path}")
        continue

    print(f"\nLoading {model_name} model...")

    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForSequenceClassification.from_pretrained(
        model_path
    ).to(device)
    model.eval()

    inputs = tokenizer(
        QUERY,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=128,
    )
    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        logits = model(**inputs).logits
        probabilities = torch.softmax(logits, dim=-1)[0]

    predicted_label = int(probabilities.argmax().item())
    confidence = float(probabilities[predicted_label].item())
    prediction = (
        "SQL Injection" if predicted_label == 1 else "Normal"
    )

    print(f"Prediction: {prediction}")
    print(f"Confidence: {confidence * 100:.2f}%")

    del model
    del tokenizer

# Inspect the training examples for similar INSERT patterns.
train_path = Path("data/train_robust_augmented.csv")

if train_path.exists():
    df = pd.read_csv(train_path)

    if {"full_query", "label"}.issubset(df.columns):
        insert_mask = df["full_query"].astype(str).str.contains(
            r"\bINSERT\s+INTO\b",
            case=False,
            regex=True,
            na=False,
        )

        inserts = df[insert_mask]

        print("\n" + "=" * 65)
        print("INSERT EXAMPLES IN THE TRAINING DATA")
        print("=" * 65)

        print("Total INSERT examples:", len(inserts))
        print("\nExamples by label (0 = Normal, 1 = SQLi):")
        print(inserts["label"].value_counts().sort_index())

        normal_inserts = inserts[inserts["label"] == 0]

        print("\nFirst five Normal INSERT examples:")
        for query in normal_inserts["full_query"].head(5):
            print("-", query)
    else:
        print("\nExpected full_query and label columns were not found.")
else:
    print("\nTraining file not found:", train_path)
