import pandas as pd
import re

FILE = "data/train_controlled_split.csv"

df = pd.read_csv(FILE)
queries = df["full_query"].fillna("").astype(str)

patterns = {
    "Numeric equality after OR":
        r"\bOR\b\s*\d+\s*=\s*\d+",

    "Quoted equality after OR":
        r"""\bOR\b\s*(['"])[^'"]+\1\s*=\s*(['"])[^'"]+\2""",

    "SQL comment markers":
        r"--|/\*|#",

    "LIKE followed by OR":
        r"\bLIKE\b.*?\bOR\b",
}

print("=" * 55)
print("TRAINING DATA: SQLi PATTERN COVERAGE")
print("=" * 55)

for name, pattern in patterns.items():
    matches = queries.str.contains(
        pattern,
        case=False,
        regex=True,
        na=False
    )

    normal_count = int(
        ((df["label"] == 0) & matches).sum()
    )

    sqli_count = int(
        ((df["label"] == 1) & matches).sum()
    )

    print(f"\n{name}")
    print(f"  Normal examples: {normal_count}")
    print(f"  SQLi examples:   {sqli_count}")

print("\nSample SQLi queries containing OR:")
samples = df[
    (df["label"] == 1)
    & queries.str.contains(r"\bOR\b", case=False, regex=True)
]["full_query"].head(5)

for query in samples:
    print("-", str(query)[:250])