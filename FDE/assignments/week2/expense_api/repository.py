from database import get_connection


def get_all_expenses() -> list[dict]:
    sql = "SELECT * FROM expenses ORDER BY id;"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def get_expense(expense_id: int) -> dict | None:
    sql = "SELECT * FROM expenses WHERE id = %s;"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (expense_id,))
            return cur.fetchone()


def add_expense(expense: dict) -> dict:
    sql = """
        INSERT INTO expenses (id, employee, category, amount, status)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING *;
    """
    params = (
        expense["id"],
        expense.get("employee"),
        expense["category"],
        expense["amount"],
        expense.get("status", "PENDING"),
    )
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            created = cur.fetchone()
        conn.commit()
        return created

def delete_expense(expense_id: int) -> bool:
    sql = "DELETE FROM expenses WHERE id = %s;"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (expense_id,))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
