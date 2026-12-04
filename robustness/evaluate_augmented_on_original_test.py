import pandas as pd
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


MODEL_PATH = "model/sqli-distilbert-augmented"
TEST_FILE = "data/test.csv"

MAX_LENGTH = 128

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

print("=" * 70)
print("EVALUATING AUGMENTED MODEL ON ORIGINAL TEST SET")
print("=" * 70)

# Load model
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_PATH
)

model.to(device)
model.eval()

# Load original untouched test set
df = pd.read_csv(TEST_FILE)

print(f"Test samples: {len(df)}")

true_labels = []
predicted_labels = []

for _, row in df.iterrows():

    query = str(row["full_query"])
    true_label = int(row["label"])

    inputs = tokenizer(
        query,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=MAX_LENGTH
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        outputs = model(**inputs)

    prediction = torch.argmax(
        outputs.logits,
        dim=-1
    ).item()

    true_labels.append(true_label)
    predicted_labels.append(prediction)


accuracy = accuracy_score(
    true_labels,
    predicted_labels
)

cm = confusion_matrix(
    true_labels,
    predicted_labels
)

print("\n" + "=" * 70)
print("RESULTS")
print("=" * 70)

print(f"\nAccuracy: {accuracy * 100:.2f}%")

print("\nConfusion Matrix:")
print(cm)

print("\nClassification Report:")
print(
    classification_report(
        true_labels,
        predicted_labels,
        target_names=[
            "Normal",
            "SQL Injection"
        ],
        digits=4
    )
)

print("=" * 70)