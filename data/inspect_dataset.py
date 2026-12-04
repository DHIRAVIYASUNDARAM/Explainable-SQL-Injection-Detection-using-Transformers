import pandas as pd
from pathlib import Path

file_path = Path("data/dataset.csv")

print("=" * 60)
print("SUPERVIZ25-SQL DATASET INSPECTION")
print("=" * 60)

if not file_path.exists():
    print("Dataset file not found!")
    exit()

print("\nDataset found:", file_path)

# Read only first 5 rows
sample = pd.read_csv(file_path, nrows=5)

print("\n1. Column Names:")
print(sample.columns.tolist())

print("\n2. Number of Columns:")
print(len(sample.columns))

print("\n3. First 5 Rows:")
print(sample.to_string())

print("\n4. Data Types:")
print(sample.dtypes)

# Count rows and labels without loading everything
print("\n5. Counting rows and labels...")
print("Please wait...")

total_rows = 0
label_counts = {}

for chunk in pd.read_csv(file_path, chunksize=100000):

    total_rows += len(chunk)

    counts = chunk["label"].value_counts()

    for label, count in counts.items():
        label_counts[label] = label_counts.get(label, 0) + count

print("\n6. Total Rows:")
print(total_rows)

print("\n7. Label Distribution:")

for label, count in sorted(label_counts.items()):
    print(f"Label {label}: {count}")

print("\n" + "=" * 60)
print("Inspection completed.")
print("=" * 60)


# import pandas as pd
# from pathlib import Path

# # New Superviz25-SQL dataset
# file_path = Path("data/dataset.csv")

# print("=" * 60)
# print("SUPERVIZ25-SQL DATASET INSPECTION")
# print("=" * 60)

# # Check file
# if not file_path.exists():
#     print("Dataset file not found!")
#     exit()

# print("\nDataset found:", file_path)

# # --------------------------------------------------
# # 1. Read only a few rows to identify columns
# # --------------------------------------------------

# sample = pd.read_csv(file_path, nrows=5)

# print("\n1. Column Names:")
# print(sample.columns.tolist())

# print("\n2. Number of Columns:")
# print(len(sample.columns))

# print("\n3. First 5 Rows:")
# print(sample.to_string())

# print("\n4. Data Types:")
# print(sample.dtypes)

# # --------------------------------------------------
# # 2. Count rows and label values using chunks
# # --------------------------------------------------

# print("\n5. Counting rows and labels...")
# print("This may take some time because the dataset is large.")

# total_rows = 0
# label_counts = {}
# duplicate_count = 0

# previous_rows = set()

# for chunk in pd.read_csv(file_path, chunksize=100000):

#     total_rows += len(chunk)

#     # Count labels
#     counts = chunk["label"].value_counts()

#     for label, count in counts.items():
#         label_counts[label] = label_counts.get(label, 0) + count

#     # Count exact duplicate rows
#     for row in chunk.astype(str).agg("|".join, axis=1):
#         if row in previous_rows:
#             duplicate_count += 1
#         else:
#             previous_rows.add(row)

# print("\n6. Total Rows:")
# print(total_rows)

# print("\n7. Label Distribution:")
# for label, count in sorted(label_counts.items()):
#     print(f"Label {label}: {count}")

# print("\n8. Duplicate Rows:")
# print(duplicate_count)

# print("\n" + "=" * 60)
# print("Inspection completed.")
# print("=" * 60)