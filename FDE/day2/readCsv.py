def read_csv(file_path):
    """
    Reads a CSV file and returns its content as a list of dictionaries.
    
    :param file_path: Path to the CSV file
    :return: List of dictionaries representing the CSV rows
    """
    import csv
    
    data = []
    try:
        with open(file_path, mode='r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                data.append(row)
    except FileNotFoundError:
        print(f"Error: The file {file_path} was not found.")    
    return data

def read_csv_with_filter(data, filter_func):
    """
    Filters the given list of dictionaries based on a provided filter function.
    
    :param data: List of dictionaries to filter
    :param filter_func: Function that returns True for rows to keep
    :return: Filtered list of dictionaries
    """
    active_invoices = []

    for invoice in data:
        if invoice.get("amount") and invoice.get("vendor_name"):
            if invoice.get("amount") > "50000" and "s" in invoice.get("vendor_name"):
                active_invoices.append(invoice)

    if active_invoices.__len__() == 0:
        active_invoices.append("No active invoices found.")
    return active_invoices

invoices = read_csv("FDE/day2/invoice.csv")

active_invoices = read_csv_with_filter(invoices, lambda row: row.get("amount") > "50000" and "s" in row.get("vendor_name", ""))
    
for invoice in active_invoices:
    print(invoice)
