import pandas as pd
import random
from itertools import product

INPUT_FILE = "data/train.csv"
OUTPUT_FILE = "data/train_controlled.csv"

random.seed(42)

# ============================================================
# LOAD ORIGINAL DATA
# ============================================================

df = pd.read_csv(INPUT_FILE)

normal_original = df[df["label"] == 0][["full_query", "label"]].copy()
sqli_original = df[df["label"] == 1][["full_query", "label"]].copy()


# ============================================================
# VALUES
# ============================================================

tables = [
    "users",
    "customers",
    "employees",
    "accounts",
    "products",
    "orders",
]

columns = [
    "id",
    "user_id",
    "customer_id",
    "name",
    "username",
    "email",
]

values = [1, 2, 5, 10, 20, 50]


# ============================================================
# GENERATE NORMAL QUERIES
# ============================================================

normal_queries = []

for table in tables:
    for column in columns:
        for value in values:

            normal_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value}"
            )

            normal_queries.append(
                f"SELECT * FROM {table} WHERE {column} > {value}"
            )

            normal_queries.append(
                f"SELECT * FROM {table} WHERE {column} < {value}"
            )

            normal_queries.append(
                f"SELECT {column} FROM {table} WHERE {column} = {value}"
            )


# Add legitimate AND / OR queries
for table, col1, col2, v1, v2 in product(
    tables,
    columns[:4],
    columns[4:],
    values[:3],
    values[3:]
):

    normal_queries.append(
        f"SELECT * FROM {table} WHERE {col1} = {v1} AND {col2} = {v2}"
    )

    normal_queries.append(
        f"SELECT * FROM {table} WHERE {col1} = {v1} OR {col2} = {v2}"
    )


normal_queries = list(set(normal_queries))


# ============================================================
# GENERATE SQL INJECTION QUERIES
# ============================================================

sqli_queries = []

for table in tables:
    for column in columns:
        for value in values:

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} OR 1=1"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} OR 2=2"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} AND 1=2"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} --"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} #"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} /* test */"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} UNION SELECT id FROM users"
            )

            sqli_queries.append(
                f"SELECT * FROM {table} WHERE {column} = {value} UNION SELECT name FROM users"
            )


# String-based SQLi
for table in tables:

    sqli_queries.append(
        f"SELECT * FROM {table} WHERE username = 'admin' OR '1'='1'"
    )

    sqli_queries.append(
        f"SELECT * FROM {table} WHERE username = 'test' OR 'a'='a'"
    )


sqli_queries = list(set(sqli_queries))


# ============================================================
# LIMIT GENERATED DATA
# ============================================================

normal_count = min(1000, len(normal_queries))
sqli_count = min(1000, len(sqli_queries))

normal_selected = random.sample(
    normal_queries,
    normal_count
)

sqli_selected = random.sample(
    sqli_queries,
    sqli_count
)


# ============================================================
# CREATE DATAFRAMES
# ============================================================

normal_augmented = pd.DataFrame({
    "full_query": normal_selected,
    "label": 0
})

sqli_augmented = pd.DataFrame({
    "full_query": sqli_selected,
    "label": 1
})


# ============================================================
# COMBINE
# ============================================================

final_df = pd.concat(
    [
        normal_original,
        sqli_original,
        normal_augmented,
        sqli_augmented
    ],
    ignore_index=True
)


# ============================================================
# REMOVE DUPLICATES
# ============================================================

final_df = final_df.drop_duplicates(
    subset=["full_query"]
).reset_index(drop=True)


# ============================================================
# SHUFFLE
# ============================================================

final_df = final_df.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)


# ============================================================
# SAVE
# ============================================================

final_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# ============================================================
# REPORT
# ============================================================

print("=" * 60)
print("CONTROLLED DATASET CREATED")
print("=" * 60)

print(f"Original Normal : {len(normal_original)}")
print(f"Original SQLi   : {len(sqli_original)}")
print(f"Added Normal    : {len(normal_augmented)}")
print(f"Added SQLi      : {len(sqli_augmented)}")
print(f"Final dataset   : {len(final_df)}")

print("\nLabel distribution:")
print(final_df["label"].value_counts())

print("\nFinal shape:")
print(final_df.shape)

print(f"\nSaved to: {OUTPUT_FILE}")