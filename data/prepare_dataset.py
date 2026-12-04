import pandas as pd
from pathlib import Path

# ============================================================
# SETTINGS
# ============================================================

INPUT_FILE = Path("data/dataset.csv")
OUTPUT_FILE = Path("data/processed_dataset.csv")

# Number of samples from each class
SAMPLES_PER_CLASS = 10000

CHUNK_SIZE = 100000

# ============================================================
# START
# ============================================================

print("=" * 60)
print("SQL INJECTION DATASET PREPARATION")
print("=" * 60)

print("\nReading original dataset in chunks...")
print("Please wait...")

# Store samples separately
normal_samples = []
attack_samples = []

# Track queries already seen
normal_queries = set()
attack_queries = set()

# ------------------------------------------------------------
# Read the large CSV in chunks
# ------------------------------------------------------------

for chunk_number, chunk in enumerate(
    pd.read_csv(
        INPUT_FILE,
        chunksize=CHUNK_SIZE,
        usecols=["full_query", "label"],
        dtype={"full_query": "string", "label": "int8"}
    ),
    start=1
):

    print(f"Processing chunk {chunk_number}...")

    # Remove missing queries
    chunk = chunk.dropna(subset=["full_query"])

    # Remove empty queries
    chunk["full_query"] = chunk["full_query"].str.strip()
    chunk = chunk[chunk["full_query"] != ""]

    # --------------------------------------------------------
    # Normal queries (label = 0)
    # --------------------------------------------------------

    normal = chunk[chunk["label"] == 0]

    for query in normal["full_query"]:
        if len(normal_queries) < SAMPLES_PER_CLASS:
            if query not in normal_queries:
                normal_queries.add(query)
                normal_samples.append({
                    "full_query": query,
                    "label": 0
                })

    # --------------------------------------------------------
    # SQL injection queries (label = 1)
    # --------------------------------------------------------

    attacks = chunk[chunk["label"] == 1]

    for query in attacks["full_query"]:
        if len(attack_queries) < SAMPLES_PER_CLASS:
            if query not in attack_queries:
                attack_queries.add(query)
                attack_samples.append({
                    "full_query": query,
                    "label": 1
                })

    # Stop when both classes have enough samples
    if (
        len(normal_samples) >= SAMPLES_PER_CLASS
        and len(attack_samples) >= SAMPLES_PER_CLASS
    ):
        print("\nEnough samples collected!")
        break

# ============================================================
# CREATE DATAFRAME
# ============================================================

normal_df = pd.DataFrame(normal_samples)
attack_df = pd.DataFrame(attack_samples)

print("\nCollected samples:")
print("Normal queries:", len(normal_df))
print("SQL injection queries:", len(attack_df))

# Combine both classes
df = pd.concat(
    [normal_df, attack_df],
    ignore_index=True
)

# Shuffle the dataset
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

# ============================================================
# SAVE
# ============================================================

df.to_csv(OUTPUT_FILE, index=False)

print("\nFinal dataset shape:")
print(df.shape)

print("\nFinal label distribution:")
print(df["label"].value_counts())

print("\nSaved to:")
print(OUTPUT_FILE)

print("\n" + "=" * 60)
print("DATASET PREPARATION COMPLETED")
print("=" * 60)