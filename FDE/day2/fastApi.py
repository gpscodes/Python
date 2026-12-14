from fastapi import FastAPI
from pathlib import Path
from readCsv import read_csv


app = FastAPI()

def read_invoices():
    invoices = read_csv("invoice.csv")
    for invoice in invoices:
        print(invoice)
    return invoices



@app.get("/invoices")
def get_invoices():
    return read_invoices()  # Convert the list of dictionaries to JSON format for the API response


@app.post("/invoices")
def create_invoice(invoice: dict):
    invoices = read_invoices()
    invoices.append(invoice)
    # Here you would typically save the updated invoices back to the CSV file or a database
    return {"message": "Invoice created successfully", "invoice": invoice}