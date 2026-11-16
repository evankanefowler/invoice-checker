import csv
from datetime import datetime

CSV_FILE = "invoices.csv"


def check_invoices(path):
    problems = []
    seen_numbers = set()

    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        # start=2 because line 1 of the file is the header
        for line_number, row in enumerate(reader, start=2):
            number = row["invoice_number"]

            # Duplicate invoice number (checked first so short rows count too)
            if number in seen_numbers:
                problems.append(f"Line {line_number}: {number} is a duplicate invoice number")
            seen_numbers.add(number)

            # Short row: DictReader fills missing columns with None
            if None in row.values():
                problems.append(f"Line {line_number}: {number} is missing fields")
                continue

            # Missing amount
            if not row["amount"].strip():
                problems.append(f"Line {line_number}: {number} is missing an amount")

            # Bad date (must be YYYY-MM-DD and a real calendar date)
            try:
                datetime.strptime(row["date"], "%Y-%m-%d")
            except ValueError:
                problems.append(f"Line {line_number}: {number} has a bad date '{row['date']}'")

    return problems


if __name__ == "__main__":
    problems = check_invoices(CSV_FILE)
    if problems:
        print(f"Found {len(problems)} problem(s):")
        for problem in problems:
            print("  -", problem)
    else:
        print("All invoices look good!")
