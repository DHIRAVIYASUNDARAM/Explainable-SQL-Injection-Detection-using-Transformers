import os
import re
import pandas as pd
import torch

from transformers import AutoTokenizer, AutoModelForSequenceClassification


# ============================================================
# SETTINGS
# ============================================================

MODEL_PATH = "model/sqli-distilbert-controlled"
TEST_FILE = "data/test.csv"
OUTPUT_FILE = "results/robustness_results.csv"

MAX_LENGTH = 128

# Number of test queries
NUM_SAMPLES = 20


# ============================================================
# HEADER
# ============================================================

print("=" * 60)
print("ROBUSTNESS TESTING - SQL INJECTION DETECTION")
print("=" * 60)


# ============================================================
# DEVICE
# ============================================================

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("\nDevice:", device)


# ============================================================
# LOAD MODEL
# ============================================================

print("\nLoading trained DistilBERT model...")

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_PATH
)

model.to(device)
model.eval()

print("Model loaded successfully.")


# ============================================================
# LOAD TEST DATA
# ============================================================

print("\nLoading test dataset...")

df = pd.read_csv(TEST_FILE)

print("Test samples available:", len(df))


# Take samples from both classes
normal_samples = df[df["label"] == 0].head(NUM_SAMPLES // 2)
sqli_samples = df[df["label"] == 1].head(NUM_SAMPLES // 2)

selected_df = pd.concat(
    [normal_samples, sqli_samples]
).reset_index(drop=True)

print("Samples selected:", len(selected_df))


# ============================================================
# CREATE ROBUSTNESS VARIATIONS
# ============================================================

def create_variations(query):
    """
    Create controlled variations of the same SQL query.
    """

    variations = {}

    # 1. Original
    variations["Original"] = query

    # 2. Uppercase
    variations["Uppercase"] = query.upper()

    # 3. Lowercase
    variations["Lowercase"] = query.lower()

    # 4. Extra whitespace
    extra_spaces = re.sub(r"\s+", "   ", query)
    variations["Extra Whitespace"] = extra_spaces

    # 5. SQL comment variation
    # Add a harmless test comment at the end.
    comment_query = query.rstrip() + " /* robustness_test */"
    variations["SQL Comment"] = comment_query

    return variations


# ============================================================
# PREDICTION FUNCTION
# ============================================================

def predict_query(query):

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

        probabilities = torch.softmax(
            outputs.logits,
            dim=-1
        )

        predicted_label = torch.argmax(
            probabilities,
            dim=-1
        ).item()

        confidence = probabilities[
            0,
            predicted_label
        ].item()

    return predicted_label, confidence


# ============================================================
# RUN ROBUSTNESS TEST
# ============================================================

print("\n" + "=" * 60)
print("RUNNING ROBUSTNESS TESTS")
print("=" * 60)

results = []

for index, row in selected_df.iterrows():

    query = str(row["full_query"])
    actual_label = int(row["label"])

    variations = create_variations(query)

    print(
        f"\nTesting query {index + 1}/{len(selected_df)}"
    )

    for variation_name, variation_query in variations.items():

        predicted_label, confidence = predict_query(
            variation_query
        )

        correct = predicted_label == actual_label

        results.append({
    "query_id": index + 1,
    "original_query": query,
    "tested_query": variation_query,
    "actual_label": actual_label,
    "variation": variation_name,
    "predicted_label": predicted_label,
    "confidence": round(confidence, 4),
    "correct": correct
})

        print(
            f"  {variation_name:<20} "
            f"Predicted: {predicted_label} "
            f"Confidence: {confidence:.4f} "
            f"{'✓' if correct else '✗'}"
        )
        if not correct:
            print("\n  !!! INCORRECT PREDICTION !!!")
            print(f"  Original query : {query}")
            print(f"  Tested variation: {variation_query}")
            print(f"  Expected label : {actual_label}")
            print(f"  Predicted label: {predicted_label}")


# ============================================================
# SAVE RESULTS
# ============================================================

results_df = pd.DataFrame(results)

os.makedirs("results", exist_ok=True)

results_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# SUMMARY
# ============================================================

print("\n" + "=" * 60)
print("ROBUSTNESS SUMMARY")
print("=" * 60)

overall_accuracy = results_df["correct"].mean()

print(
    f"\nOverall Robustness Accuracy: "
    f"{overall_accuracy * 100:.2f}%"
)

print("\nAccuracy by Variation:")

variation_accuracy = (
    results_df
    .groupby("variation")["correct"]
    .mean()
    .sort_values(ascending=False)
)

for variation, accuracy in variation_accuracy.items():

    print(
        f"{variation:<20}: "
        f"{accuracy * 100:.2f}%"
    )


# ============================================================
# SAVE
# ============================================================

print("\nResults saved to:")
print(OUTPUT_FILE)

print("\n" + "=" * 60)
print("ROBUSTNESS TESTING COMPLETED")
print("=" * 60)