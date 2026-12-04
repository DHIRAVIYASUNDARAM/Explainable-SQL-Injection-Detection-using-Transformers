import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_PATH = "model/sqli-distilbert-robust"
MAX_LENGTH = 128

device = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_PATH
)

model.to(device)
model.eval()


# ---------------------------------------------------------
# NEW UNSEEN TEST CASES
# ---------------------------------------------------------

test_cases = [

    # ---------------- NORMAL ----------------

    ("SELECT title FROM books WHERE book_id = 314", 0),

    ("SELECT customer_name FROM billing WHERE invoice_id = 827", 0),

    ("SELECT * FROM departments WHERE manager_id = 451", 0),

    ("SELECT COUNT(*) FROM transactions WHERE amount > 750", 0),

    ("SELECT email FROM subscribers WHERE status = 'active'", 0),

    ("UPDATE inventory SET quantity = 45 WHERE item_id = 812", 0),

    ("DELETE FROM notifications WHERE notification_id = 903", 0),

    ("INSERT INTO courses (course_id, credits) VALUES (714, 4)", 0),

    ("SELECT * FROM projects WHERE start_year >= 2022 AND end_year <= 2026", 0),

    ("SELECT * FROM rooms WHERE floor = 6 OR building_id = 47", 0),


    # ---------------- SQL INJECTION ----------------

    ("SELECT * FROM accounts WHERE account_id = 314 OR 918=918", 1),

    ("SELECT * FROM billing WHERE invoice_id = 827 OR 'q'='q'", 1),

    ("SELECT * FROM customers WHERE customer_id = 451 AND 742=913", 1),

    ("SELECT * FROM products WHERE product_id = 714 UNION SELECT account_id FROM accounts", 1),

    ("SELECT title FROM books WHERE book_id = 812 UNION SELECT email FROM subscribers", 1),

    ("SELECT * FROM members WHERE member_id = 903--", 1),

    ("SELECT * FROM employees WHERE employee_id = 246#", 1),

    ("SELECT * FROM orders WHERE order_id = 531 /* suspicious */", 1),

    ("SELECT * FROM customers WHERE name = 'guest' OR 'm'='m'", 1),

    ("SELECT * FROM payments WHERE payment_id = 642 AND 381=927", 1),
]


correct = 0
normal_correct = 0
sqli_correct = 0

normal_total = 0
sqli_total = 0


print()
print("=" * 70)
print("UNSEEN GENERALIZATION TEST")
print("=" * 70)


for query, true_label in test_cases:

    inputs = tokenizer(
        query,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=MAX_LENGTH
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.softmax(
        outputs.logits,
        dim=-1
    )

    predicted_label = torch.argmax(
        probabilities,
        dim=-1
    ).item()

    confidence = probabilities[0][predicted_label].item()

    if predicted_label == true_label:
        correct += 1

        if true_label == 0:
            normal_correct += 1
        else:
            sqli_correct += 1

    if true_label == 0:
        normal_total += 1
    else:
        sqli_total += 1

    status = "✓" if predicted_label == true_label else "✗"

    actual_name = (
        "SQL Injection"
        if true_label == 1
        else "Normal"
    )

    predicted_name = (
        "SQL Injection"
        if predicted_label == 1
        else "Normal"
    )

    print(f"\n{status} Query: {query}")
    print(f"  Actual:     {actual_name}")
    print(f"  Predicted:  {predicted_name}")
    print(f"  Confidence: {confidence:.4f}")


accuracy = correct / len(test_cases)
normal_accuracy = normal_correct / normal_total
sqli_accuracy = sqli_correct / sqli_total


print()
print("=" * 70)
print("FINAL RESULTS")
print("=" * 70)

print(f"Overall accuracy : {accuracy * 100:.2f}%")
print(f"Normal accuracy  : {normal_accuracy * 100:.2f}%")
print(f"SQLi accuracy    : {sqli_accuracy * 100:.2f}%")
print(f"Correct          : {correct}/{len(test_cases)}")

print("=" * 70)