def determine_approval(expense: dict) -> str:
    """Determine the approval status for a single expense dictionary."""
    employee = expense.get("employee")
    amount = float(expense.get("amount", 0))
    category = str(expense.get("category", "")).upper()

    if not employee or not str(employee).strip():
        return "INVALID"

    if amount > 50000:
        return "FINANCE_REVIEW"

    if category == "TRAINING":
        if amount >= 10000:
            return "MANAGER_REVIEW"
        return "AUTO_APPROVE"

    if amount >= 5000:
        return "MANAGER_REVIEW"
    return "AUTO_APPROVE"



def with_approval(expense: dict) -> dict:
    """Return a shallow copy of the expense dict with the 'approval' key added."""
    return {
        **expense,
        "approval": determine_approval(expense),
    }


def summarize(expenses: list[dict]) -> dict:
    """Aggregate total claims, total amount, approval counts, and category sums."""
    by_approval = {
        "AUTO_APPROVE": 0,
        "MANAGER_REVIEW": 0,
        "FINANCE_REVIEW": 0,
        "INVALID": 0,
    }
    by_category: dict[str, float] = {}
    total_amount = 0.0

    for exp in expenses:
        amount = float(exp.get("amount", 0.0))
        category = exp.get("category", "UNKNOWN")
        approval = exp.get("approval") or determine_approval(exp)

        total_amount += amount
        by_approval[approval] = by_approval.get(approval, 0) + 1
        by_category[category] = round(by_category.get(category, 0.0) + amount, 2)

    return {
        "total_claims": len(expenses),
        "total_amount": round(total_amount, 2),
        "by_approval": by_approval,
        "by_category": by_category,
    }
