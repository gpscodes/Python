import csv
import json
from pathlib import Path

input_path = Path("data/expenses.csv")
output_path = Path("data/expenses.json")

loaded = []
seen_ids = set()
skipped_ids = []

with input_path.open(mode="r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        raw_id = row.get("id", "").strip()
        raw_amount = row.get("amount", "").strip()

        try:
            expense_id = int(raw_id)
            amount = float(raw_amount)
        except ValueError:
            skipped_ids.append(raw_id)
            continue

        if amount <= 0 or expense_id in seen_ids:
            skipped_ids.append(expense_id)
            continue

        seen_ids.add(expense_id)

        employee = row.get("employee", "").strip() or None
        category = row.get("category", "").strip()

        loaded.append({
            "id": expense_id,
            "employee": employee,
            "category": category,
            "amount": amount,
            "status": "PENDING",
        })

with output_path.open(mode="w", encoding="utf-8") as f:
    json.dump(loaded, f, indent=2)

skipped_str = ", ".join(str(i) for i in skipped_ids)
print(f"Loaded {len(loaded)}, skipped {len(skipped_ids)} (ids {skipped_str})")