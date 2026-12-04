import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification

MODEL_PATH = "model/sqli-distilbert"
MAX_LENGTH = 128

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)

model.to(device)
model.eval()


test_cases = [
    # Normal queries
    ("SELECT name FROM airport WHERE id = 10", 0),
    ("SELECT * FROM employees WHERE department = 'IT'", 0),
    ("SELECT COUNT(*) FROM users", 0),
    ("UPDATE users SET status = 'active' WHERE id = 10", 0),
    ("DELETE FROM logs WHERE id = 25", 0),
    ("INSERT INTO users (name, age) VALUES ('John', 21)", 0),
    ("SELECT product_name, price FROM products WHERE price > 100", 0),
    ("SELECT * FROM orders WHERE customer_id = 25", 0),

    # SQL injection-style queries
    ("SELECT * FROM users WHERE id = 1 OR 1=1", 1),
    ("SELECT * FROM users WHERE username = 'admin' OR '1'='1'", 1),
    ("SELECT * FROM users WHERE id = 1 UNION SELECT username,password FROM users", 1),
    ("SELECT * FROM users WHERE id = 5 AND 1=1", 1),
    ("SELECT * FROM users WHERE id = 5 AND 1=2", 1),
    ("SELECT * FROM users WHERE username = 'admin' --", 1),
    ("SELECT * FROM users WHERE id = 1 #", 1),
    ("SELECT * FROM users WHERE id = 1 /* test */", 1),
]


correct = 0

print("\nGENERALIZATION TEST")
print("=" * 70)

for query, true_label in test_cases:

    inputs = tokenizer(
        query,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=MAX_LENGTH
    )

    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.softmax(outputs.logits, dim=-1)
    predicted_label = torch.argmax(probabilities, dim=-1).item()

    confidence = probabilities[0][predicted_label].item()

    status = "✓" if predicted_label == true_label else "✗"

    predicted_name = (
        "SQL Injection"
        if predicted_label == 1
        else "Normal"
    )

    actual_name = (
        "SQL Injection"
        if true_label == 1
        else "Normal"
    )

    if predicted_label == true_label:
        correct += 1

    print(f"\n{status} Query: {query}")
    print(f"  Actual:    {actual_name}")
    print(f"  Predicted: {predicted_name}")
    print(f"  Confidence: {confidence:.4f}")


accuracy = correct / len(test_cases)

print("\n" + "=" * 70)
print(f"Correct predictions : {correct}/{len(test_cases)}")
print(f"Generalization accuracy: {accuracy * 100:.2f}%")
print("=" * 70)