import pandas as pd
import random

INPUT_FILE = "data/train.csv"
OUTPUT_FILE = "data/train_augmented.csv"

random.seed(42)

# Load original training data
df = pd.read_csv(INPUT_FILE)

# ---------------------------------------------------------
# Diverse SQL Injection patterns
# ---------------------------------------------------------

boolean_templates = [
    "SELECT * FROM {table} WHERE {column} = {value} OR 1=1",
    "SELECT * FROM {table} WHERE {column} = {value} OR 2=2",
    "SELECT * FROM {table} WHERE {column} = {value} OR 3=3",
    "SELECT * FROM {table} WHERE {column} = {value} AND 1=1",
    "SELECT * FROM {table} WHERE {column} = {value} AND 1=2",
    "SELECT * FROM {table} WHERE {column} = {value} OR 'a'='a'",
    "SELECT * FROM {table} WHERE {column} = {value} OR 'x'='x'",
]

union_templates = [
    "SELECT {column} FROM {table} WHERE id = {value} UNION SELECT {column} FROM users",
    "SELECT {column} FROM {table} WHERE id = {value} UNION SELECT username FROM users",
    "SELECT * FROM {table} WHERE id = {value} UNION SELECT id FROM accounts",
    "SELECT * FROM {table} WHERE id = {value} UNION SELECT name FROM users",
]

comment_templates = [
    "SELECT * FROM {table} WHERE {column} = {value} --",
    "SELECT * FROM {table} WHERE {column} = {value} #",
    "SELECT * FROM {table} WHERE {column} = {value} /* comment */",
]

nested_templates = [
    "SELECT * FROM {table} WHERE id = {value} AND EXISTS (SELECT 1 FROM users)",
    "SELECT * FROM {table} WHERE id = {value} AND (SELECT COUNT(*) FROM users) > 0",
    "SELECT * FROM {table} WHERE {column} = {value} OR EXISTS (SELECT 1 FROM users)",
]

tables = [
    "users",
    "customers",
    "employees",
    "accounts",
    "products",
    "orders",
    "students",
    "members",
    "profiles",
    "payments"
]

columns = [
    "id",
    "user_id",
    "customer_id",
    "username",
    "name",
    "email",
    "account_id",
    "product_id"
]

values = [
    1, 2, 3, 5, 7, 10, 15, 20, 25, 50, 100
]

all_templates = (
    boolean_templates
    + union_templates
    + comment_templates
    + nested_templates
)

# ---------------------------------------------------------
# Generate diverse SQLi queries
# ---------------------------------------------------------

generated_queries = set()

while len(generated_queries) < 2000:

    template = random.choice(all_templates)

    query = template.format(
        table=random.choice(tables),
        column=random.choice(columns),
        value=random.choice(values)
    )

    generated_queries.add(query)

# ---------------------------------------------------------
# Create variations
# ---------------------------------------------------------

augmented_queries = []

for query in generated_queries:

    # Original
    augmented_queries.append(query)

    # Uppercase
    augmented_queries.append(query.upper())

    # Lowercase
    augmented_queries.append(query.lower())

    # Extra whitespace
    augmented_queries.append(
        query.replace(" ", "   ")
    )

# Remove duplicates
augmented_queries = list(set(augmented_queries))

# Create dataframe
augmented_df = pd.DataFrame({
    "full_query": augmented_queries,
    "label": 1
})

# ---------------------------------------------------------
# Balance dataset
# ---------------------------------------------------------

normal_df = df[df["label"] == 0].copy()
original_sqli_df = df[df["label"] == 1].copy()

# Combine original SQLi + generated SQLi
sqli_df = pd.concat(
    [original_sqli_df, augmented_df],
    ignore_index=True
)

# Remove duplicates
sqli_df = sqli_df.drop_duplicates(
    subset=["full_query"]
).reset_index(drop=True)

# Match number of SQLi and Normal samples
target_size = max(
    len(normal_df),
    len(sqli_df)
)

# We want balanced classes
normal_target = target_size
sqli_target = target_size

# Upsample normal data if required
if len(normal_df) < normal_target:
    normal_df = normal_df.sample(
        n=normal_target,
        replace=True,
        random_state=42
    )

# Downsample SQLi only if necessary
if len(sqli_df) > sqli_target:
    sqli_df = sqli_df.sample(
        n=sqli_target,
        random_state=42
    )

# If SQLi is smaller, sample with replacement
elif len(sqli_df) < sqli_target:
    sqli_df = sqli_df.sample(
        n=sqli_target,
        replace=True,
        random_state=42
    )

# Combine
final_df = pd.concat(
    [
        normal_df[["full_query", "label"]],
        sqli_df[["full_query", "label"]]
    ],
    ignore_index=True
)

# Shuffle
final_df = final_df.sample(
    frac=1,
    random_state=42
).reset_index(drop=True)

# Save
final_df.to_csv(
    OUTPUT_FILE,
    index=False
)

# ---------------------------------------------------------
# Results
# ---------------------------------------------------------

print("=" * 60)
print("IMPROVED AUGMENTED DATASET")
print("=" * 60)

print(f"Original training samples : {len(df)}")
print(f"Generated SQLi queries    : {len(augmented_df)}")
print(f"Final dataset size        : {len(final_df)}")

print("\nLabel distribution:")
print(final_df["label"].value_counts())

print("\nFinal dataset shape:")
print(final_df.shape)

print(f"\nSaved to: {OUTPUT_FILE}")