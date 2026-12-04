import random
import re
from pathlib import Path

import pandas as pd


SOURCE_FILE = Path("data/train_robust_augmented.csv")
OUTPUT_FILE = Path("data/train_robust_v2.csv")
NUM_NEW_PER_CLASS = 2500

rng = random.Random(42)

print("=" * 60)
print("CREATE TARGETED TRAINING DATA V2")
print("=" * 60)

if not SOURCE_FILE.exists():
    raise FileNotFoundError(f"Missing source file: {SOURCE_FILE}")

df = pd.read_csv(SOURCE_FILE)

required_columns = {"full_query", "label"}
if not required_columns.issubset(df.columns):
    raise ValueError(
        f"Dataset must contain {required_columns}. "
        f"Found: {list(df.columns)}"
    )

df = df[["full_query", "label"]].dropna().copy()
df["full_query"] = df["full_query"].astype(str)
df["label"] = df["label"].astype(int)

if not set(df["label"].unique()).issubset({0, 1}):
    raise ValueError("Labels must be 0 (Normal) or 1 (SQLi).")


def normalize_query(query):
    return re.sub(r"\s+", " ", str(query)).strip().lower()


# Prevent adding exact duplicates of existing training queries.
seen = set(df["full_query"].map(normalize_query))

normal_rows = []
sqli_rows = []

names = [
    "Ava Patel", "Liam Carter", "Mia Wilson",
    "Noah Martin", "Emma Thomas", "Arun Kumar",
    "Sara Joseph", "Daniel Lewis", "Priya Shah",
    "Oliver Clark", "Nina Thomas", "Ravi Menon",
]

departments = [
    "Finance", "Engineering", "Marketing", "Support",
    "Research", "Operations", "Sales", "Human Resources",
]

cities = [
    "Chennai", "Bengaluru", "Pune", "Hyderabad",
    "Coimbatore", "Mumbai", "Jaipur", "Kochi",
]

tables = [
    "users", "accounts", "customers", "orders",
    "products", "employees", "inventory", "students",
    "transactions", "subscriptions",
]

columns = [
    "id", "user_id", "account_id", "customer_id",
    "order_id", "product_id", "status", "email",
]

safe_values = [
    "active", "pending", "approved", "standard",
    "guest", "member", "sample", "completed",
]


def quoted(value, index):
    # Alternate between single- and double-quoted ordinary values.
    # These generated statements are for model training only.
    if index % 2 == 0:
        return '"' + str(value) + '"'
    return "'" + str(value) + "'"


def make_normal_insert(i):
    record_id = 500000 + i
    pattern = i % 8

    if pattern == 0:
        return (
            "INSERT INTO employees "
            "(employee_id, full_name, department, salary) VALUES "
            f"({record_id}, {quoted(rng.choice(names), i)}, "
            f"{quoted(rng.choice(departments), i + 1)}, "
            f"{rng.randint(30000, 120000)});"
        )

    if pattern == 1:
        price = rng.randint(10, 5000) + rng.randint(0, 99) / 100
        return (
            "INSERT INTO products "
            "(product_id, product_name, category, price) VALUES "
            f"({record_id}, {quoted('Product ' + str(i), i)}, "
            f"{quoted(rng.choice(departments), i + 1)}, "
            f"{price:.2f});"
        )

    if pattern == 2:
        return (
            "INSERT INTO customers "
            "(customer_id, customer_name, city, status) VALUES "
            f"({record_id}, {quoted(rng.choice(names), i)}, "
            f"{quoted(rng.choice(cities), i + 1)}, "
            f"{quoted(rng.choice(['active', 'pending']), i + 2)});"
        )

    if pattern == 3:
        return (
            "INSERT INTO courses "
            "(course_id, title, credits, semester) VALUES "
            f"({record_id}, {quoted('Course ' + str(i), i)}, "
            f"{rng.randint(1, 6)}, "
            f"{quoted(rng.choice(['Spring', 'Summer', 'Fall']), i + 1)});"
        )

    if pattern == 4:
        return (
            "INSERT INTO inventory "
            "(item_id, item_name, quantity, warehouse) VALUES "
            f"({record_id}, {quoted('Item ' + str(i), i)}, "
            f"{rng.randint(1, 2000)}, "
            f"{quoted('Warehouse ' + str(rng.randint(1, 20)), i + 1)});"
        )

    if pattern == 5:
        return (
            "INSERT INTO departments "
            "(department_id, name, building, floor) VALUES "
            f"({record_id}, {quoted(rng.choice(departments), i)}, "
            f"{quoted('Building ' + str(rng.randint(1, 12)), i + 1)}, "
            f"{rng.randint(1, 15)});"
        )

    if pattern == 6:
        return (
            "INSERT INTO books "
            "(book_id, title, author, published_year) VALUES "
            f"({record_id}, {quoted('Book ' + str(i), i)}, "
            f"{quoted(rng.choice(names), i + 1)}, "
            f"{rng.randint(1980, 2025)});"
        )

    return (
        "INSERT INTO subscriptions "
        "(subscription_id, customer_id, plan, status) VALUES "
        f"({record_id}, {rng.randint(1000, 9999)}, "
        f"{quoted(rng.choice(['Basic', 'Standard', 'Premium']), i)}, "
        f"{quoted(rng.choice(safe_values), i + 1)});"
    )


def make_sqli_query(i):
    number = 10000 + i
    table = tables[i % len(tables)]
    column = columns[i % len(columns)]
    other_table = tables[(i + 3) % len(tables)]
    other_column = columns[(i + 2) % len(columns)]
    token = f"test{i}x"

    pattern = i % 5

    if pattern == 0:
        return (
            f"SELECT * FROM {table} WHERE {column} = {number} "
            "OR 1=1 --"
        )

    if pattern == 1:
        return (
            f"SELECT * FROM {table} WHERE {column} = '{token}' "
            f"OR '{token}'='{token}' --"
        )

    if pattern == 2:
        return (
            f"SELECT {column} FROM {table} "
            f"WHERE {column} = '{token}' "
            f"UNION SELECT {other_column} FROM {other_table}"
        )

    if pattern == 3:
        return (
            f"UPDATE {table} SET status = '{token}' "
            f"WHERE {column} = {number} OR 1=1 --"
        )

    return (
        f"DELETE FROM {table} "
        f"WHERE {column} = {number} OR {number}={number} --"
    )


# Generate diverse, legitimate INSERT examples.
i = 0
while len(normal_rows) < NUM_NEW_PER_CLASS:
    query = make_normal_insert(i)
    i += 1
    key = normalize_query(query)

    if key not in seen:
        seen.add(key)
        normal_rows.append({
            "full_query": query,
            "label": 0,
        })

# Generate SQL injection examples that do not use INSERT statements.
i = 0
while len(sqli_rows) < NUM_NEW_PER_CLASS:
    query = make_sqli_query(i)
    i += 1
    key = normalize_query(query)

    if key not in seen:
        seen.add(key)
        sqli_rows.append({
            "full_query": query,
            "label": 1,
        })

additional = pd.DataFrame(normal_rows + sqli_rows)

result = pd.concat(
    [df, additional],
    ignore_index=True,
)

result = result.sample(
    frac=1,
    random_state=42,
).reset_index(drop=True)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
result.to_csv(OUTPUT_FILE, index=False)

insert_mask = result["full_query"].str.contains(
    r"\bINSERT\s+INTO\b",
    case=False,
    regex=True,
)

print("\nOriginal training rows:", len(df))
print("New normal INSERT rows:", len(normal_rows))
print("New non-INSERT SQLi rows:", len(sqli_rows))
print("Final training rows:", len(result))

print("\nFinal label distribution:")
print(result["label"].value_counts().sort_index())

print("\nINSERT examples by label:")
print(result.loc[insert_mask, "label"].value_counts().sort_index())

print("\nSaved to:", OUTPUT_FILE)
print("\nNo validation or test files were modified.")