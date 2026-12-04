import pandas as pd
from pathlib import Path

file_path = Path("data/processed_dataset.csv")

print("=" * 60)
print("PROCESSED DATASET CHECK")
print("=" * 60)

df = pd.read_csv(file_path)

print("\n1. Shape:")
print(df.shape)

print("\n2. Columns:")
print(df.columns.tolist())

print("\n3. Label distribution:")
print(df["label"].value_counts())

print("\n4. Duplicate queries:")
print(df["full_query"].duplicated().sum())

print("\n5. Missing values:")
print(df.isnull().sum())

print("\n6. Sample queries:")

for i, row in df.head(10).iterrows():
    print(f"\nQuery {i + 1}")
    print("Label:", row["label"])
    print("Query:", row["full_query"])

print("\n" + "=" * 60)
print("CHECK COMPLETED")
print("=" * 60)