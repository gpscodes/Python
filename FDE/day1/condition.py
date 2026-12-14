invoice = {
    "invoice_number": "INV-001",
    "date": "2023-06-01",
    "customer": {
        "name": "John Doe",
        "address": "123 Main St, Anytown, USA"  
    }
}

for item in invoice["items"]:
    print(f"Item: {item['description']}, Quantity: {item['quantity']}, Price: {item['price']}")
