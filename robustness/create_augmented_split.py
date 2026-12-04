import pandas as pd
from sklearn.model_selection import train_test_split

INPUT_FILE = "data/train_augmented.csv"

TRAIN_FILE = "data/train_augmented_split.csv"
VALIDATION_FILE = "data/validation_augmented.csv"

df = pd.read_csv(INPUT_FILE)

# First split:
# 90% training, 10% validation
train_df, validation_df = train_test_split(
    df,
    test_size=0.10,
    random_state=42,
    stratify=df["label"]
)

train_df = train_df.reset_index(drop=True)
validation_df = validation_df.reset_index(drop=True)

train_df.to_csv(TRAIN_FILE, index=False)
validation_df.to_csv(VALIDATION_FILE, index=False)

print("=" * 60)
print("AUGMENTED TRAIN / VALIDATION SPLIT")
print("=" * 60)

print(f"Training samples   : {len(train_df)}")
print(f"Validation samples : {len(validation_df)}")

print("\nTraining distribution:")
print(train_df["label"].value_counts())

print("\nValidation distribution:")
print(validation_df["label"].value_counts())

print("\nFiles created:")
print(TRAIN_FILE)
print(VALIDATION_FILE)