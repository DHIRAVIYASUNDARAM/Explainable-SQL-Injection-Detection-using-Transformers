import random
import re
from pathlib import Path

import pandas as pd

# ------------------------------------------------------------
# PATHS
# ------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data" / "train_controlled_split.csv"
OUTPUT_FILE = ROOT / "data" / "train_robust_augmented.csv"

random.seed(42)

SAMPLES_PER_CLASS = 800

# ------------------------------------------------------------
# LOAD EXISTING TRAINING DATA
# ------------------------------------------------------------

df = pd.read_csv(INPUT_FILE)

required = {"full_query", "label"}
if not required.issubset(df.columns):
    raise ValueError(f"Expected columns: {required}")

df["full_query"] = df["full_query"].fillna("").astype(str)
df["label"] = df["label"].astype(int)

existing_queries = set(df["full_query"])
generated = []

tables = ["users", "employees", "products", "accounts"]
columns = ["id", "user_id", "product_id", "employee_id"]
words = ["guest", "reader", "sample", "visitor", "member", "item"]
categories = ["Electronics", "Stationery", "Accessories", "Books"]


def vary_format(query):
    """Produce harmless formatting variations for training."""
    choice = random.randint(0, 3)

    if choice == 1:
        query = query.upper()
    elif choice == 2:
        query = query.lower()
    elif choice == 3:
        query = re.sub(r"\s+", "   ", query)

    return query


def add_unique(query, label):
    """Avoid duplicate inputs and contradictory labels."""
    query = vary_format(query)

    if query not in existing_queries:
        existing_queries.add(query)
        generated.append({
            "full_query": query,
            "label": label
        })
        return True

    return False


# ------------------------------------------------------------
# NORMAL SQL EXAMPLES
# Label 0 = Normal
# ------------------------------------------------------------

normal_count = 0
attempts = 0

while normal_count < SAMPLES_PER_CLASS and attempts < 20000:
    attempts += 1

    table = random.choice(tables)
    column = random.choice(columns)
    n1 = random.randint(2, 9000)
    n2 = n1 + random.randint(1, 100)
    word1, word2 = random.sample(words, 2)
    category1, category2 = random.sample(categories, 2)

    templates = [
        (
            f"SELECT * FROM {table} "
            f"WHERE {column} = {n1} OR {column} = {n2}"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE username = '{word1}' "
            f"OR username = '{word2}'"
        ),
        (
            f"SELECT id, name FROM {table} "
            f"WHERE category = '{category1}' "
            f"OR category = '{category2}'"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE status = 'active' "
            f"OR status = 'pending'"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE score < {n1} OR score > {n2}"
        ),
        (
            f"SELECT name FROM {table} "
            f"WHERE name LIKE '%{word1}%' "
            f"OR category = '{category1}'"
        ),
        (
            f"SELECT name FROM {table} "
            f"/* reporting query */ WHERE {column} = {n1}"
        ),
    ]

    if add_unique(random.choice(templates), 0):
        normal_count += 1


# ------------------------------------------------------------
# SQL INJECTION EXAMPLES
# Label 1 = SQL Injection
# ------------------------------------------------------------

sqli_count = 0
attempts = 0

while sqli_count < SAMPLES_PER_CLASS and attempts < 20000:
    attempts += 1

    table = random.choice(tables)
    column = random.choice(columns)
    n = random.randint(2, 9000)
    word = random.choice(words)

    templates = [
        (
            f"SELECT * FROM {table} "
            f"WHERE {column} = {n} OR {n}={n}"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE username = '{word}' "
            f"OR '{word}'='{word}' -- test"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE {column} = '{word}' "
            f"OR '{word}' = '{word}' /* test */"
        ),
        (
            f"SELECT id, name FROM demo_products "
            f"WHERE name LIKE '%{word}%' "
            f"OR '{word}'='{word}' --"
        ),
        (
            f"SELECT * FROM {table} "
            f"WHERE category = '{word}' "
            f"oR '{word}' = '{word}' #"
        ),
        (
            f"SELECT id, name, category FROM demo_products "
            f"WHERE name LIKE '%'' OR '{word}'='{word}' --%'"
        ),
    ]

    if add_unique(random.choice(templates), 1):
        sqli_count += 1


# ------------------------------------------------------------
# COMBINE AND SAVE
# ------------------------------------------------------------

if normal_count != SAMPLES_PER_CLASS or sqli_count != SAMPLES_PER_CLASS:
    raise RuntimeError(
        "Could not generate the requested number of unique examples."
    )

synthetic = pd.DataFrame(generated)

final_df = pd.concat(
    [df, synthetic],
    ignore_index=True
)

final_df = final_df.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

final_df.to_csv(OUTPUT_FILE, index=False)

print("=" * 55)
print("TARGETED TRAINING DATA CREATED")
print("=" * 55)
print("Original training samples:", len(df))
print("New Normal examples:", normal_count)
print("New SQLi examples:", sqli_count)
print("Final training samples:", len(final_df))
print("\nLabel distribution:")
print(final_df["label"].value_counts().sort_index())
print("\nSaved to:", OUTPUT_FILE)