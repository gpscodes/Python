import json
from pathlib import Path
from database import get_connection


def seed():
    data_path = Path("data/expenses.json")
    with data_path.open(mode="r", encoding="utf-8") as f:
        expenses = json.load(f)

    insert_sql = """
        INSERT INTO expenses (id, employee, category, amount, status)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (id) DO NOTHING;
    """

    with get_connection() as conn:
        with conn.cursor() as cur:
            for exp in expenses:
                cur.execute(
                    insert_sql,
                    (
                        exp["id"],
                        exp["employee"],
                        exp["category"],
                        exp["amount"],
                        exp["status"],
                    ),
                )
            # Keep the id sequence in sync so future inserts don't collide with seeded IDs
            cur.execute(
                "SELECT setval(pg_get_serial_sequence('expenses', 'id'), COALESCE(MAX(id), 1)) FROM expenses;"
            )
        conn.commit()

    print(f"Seeded {len(expenses)} records.")


if __name__ == "__main__":
    seed()
