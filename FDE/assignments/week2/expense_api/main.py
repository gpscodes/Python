from fastapi import FastAPI, HTTPException
from models import Expense
import repository
import service

app = FastAPI()


@app.get("/expenses")
def list_expenses():
    expenses = repository.get_all_expenses()
    return [service.with_approval(exp) for exp in expenses]


@app.get("/expenses/{expense_id}")
def get_expense(expense_id: int):
    expense = repository.get_expense(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return service.with_approval(expense)


@app.post("/expenses", status_code=201)
def create_expense(expense: Expense):
    if repository.get_expense(expense.id) is not None:
        raise HTTPException(status_code=400, detail=f"Expense {expense.id} already exists")
    created = repository.add_expense(expense.model_dump())
    return service.with_approval(created)


@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    deleted = repository.delete_expense(expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return {"deleted": expense_id}


@app.get("/summary")
def get_summary():
    expenses = repository.get_all_expenses()
    return service.summarize(expenses)
