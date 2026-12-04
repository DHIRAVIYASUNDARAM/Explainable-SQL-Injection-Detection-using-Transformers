import pandas as pd
from sklearn.model_selection import train_test_split
from pathlib import Path

# ============================================================
# FILE PATHS
# ============================================================

INPUT_FILE = Path("data/processed_dataset.csv")

TRAIN_FILE = Path("data/train.csv")
VAL_FILE = Path("data/validation.csv")
TEST_FILE = Path("data/test.csv")

# ============================================================
# LOAD DATASET
# ============================================================

print("=" * 60)
print("TRAIN / VALIDATION / TEST SPLIT")
print("=" * 60)

df = pd.read_csv(INPUT_FILE)

print("\nOriginal dataset:")
print(df.shape)

print("\nOriginal label distribution:")
print(df["label"].value_counts())

# ============================================================
# FIRST SPLIT
# 70% TRAIN + 30% TEMPORARY
# ============================================================

train_df, temp_df = train_test_split(
    df,
    test_size=0.30,
    random_state=42,
    stratify=df["label"]
)

# ============================================================
# SECOND SPLIT
# 15% VALIDATION + 15% TEST
#
# temp = 30%
# Half of temp = 15% of total
# ============================================================

val_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    random_state=42,
    stratify=temp_df["label"]
)

# ============================================================
# SHUFFLE
# ============================================================

train_df = train_df.sample(frac=1, random_state=42).reset_index(drop=True)
val_df = val_df.sample(frac=1, random_state=42).reset_index(drop=True)
test_df = test_df.sample(frac=1, random_state=42).reset_index(drop=True)

# ============================================================
# SAVE
# ============================================================

train_df.to_csv(TRAIN_FILE, index=False)
val_df.to_csv(VAL_FILE, index=False)
test_df.to_csv(TEST_FILE, index=False)

# ============================================================
# DISPLAY RESULTS
# ============================================================

print("\n" + "=" * 60)

print("\nTRAINING SET")
print("Shape:", train_df.shape)
print(train_df["label"].value_counts())

print("\nVALIDATION SET")
print("Shape:", val_df.shape)
print(val_df["label"].value_counts())

print("\nTEST SET")
print("Shape:", test_df.shape)
print(test_df["label"].value_counts())

print("\n" + "=" * 60)
print("FILES CREATED")
print("=" * 60)

print("\n", TRAIN_FILE)
print(" ", VAL_FILE)
print(" ", TEST_FILE)

print("\nDataset splitting completed successfully!")