import csv
import math
from datetime import datetime

import psycopg
from psycopg.rows import dict_row

CSV_FILE = "invoices.csv"


def check_rows(rows):
    """Check rows: dicts with label, invoice_number, customer, amount, invoice_date."""
    problems = []
    seen_numbers = set()

    for row in rows:
        label = row["label"]
        number = row["invoice_number"]

        # Duplicate invoice number (checked first so short rows count too)
        if number in seen_numbers:
            problems.append(f"{label}: {number} is a duplicate invoice number")
        seen_numbers.add(number)

        # Short row: a missing field is None (from the CSV or NULL from the database)
        if None in row.values():
            problems.append(f"{label}: {number} is missing fields")
            continue

        # Missing amount
        if not row["amount"].strip():
            problems.append(f"{label}: {number} is missing an amount")

        # Invalid or non-positive amount (allows "$" and thousands commas)
        else:
            amount = row["amount"].strip().removeprefix("$").replace(",", "")
            try:
                value = float(amount)
            except ValueError:
                value = math.nan  # not a number at all; treat like nan
            # isfinite rejects nan and inf, which float() otherwise accepts
            if not math.isfinite(value):
                problems.append(f"{label}: {number} has an invalid amount '{row['amount']}'")
            elif value <= 0:
                problems.append(f"{label}: {number} has a non-positive amount '{row['amount']}'")

        # Bad date (must be YYYY-MM-DD and a real calendar date)
        try:
            datetime.strptime(row["invoice_date"], "%Y-%m-%d")
        except ValueError:
            problems.append(f"{label}: {number} has a bad date '{row['invoice_date']}'")

    return problems


def check_invoices(path):
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        # start=2 because line 1 of the file is the header
        for line_number, row in enumerate(reader, start=2):
            rows.append({
                "label": f"Line {line_number}",
                "invoice_number": row["invoice_number"],
                "customer": row["customer"],
                "amount": row["amount"],
                "invoice_date": row["date"],
            })
    return check_rows(rows)


def check_staging():
    with psycopg.connect("dbname=invoice_checker", row_factory=dict_row) as conn:
        rows = conn.execute(
            "SELECT id, invoice_number, customer, amount, invoice_date"
            " FROM tb_invoice_staging ORDER BY id"
        ).fetchall()
    for row in rows:
        row["label"] = f"Row {row.pop('id')}"
    return check_rows(rows)


if __name__ == "__main__":
    problems = check_invoices(CSV_FILE)
    if problems:
        print(f"Found {len(problems)} problem(s):")
        for problem in problems:
            print("  -", problem)
    else:
        print("All invoices look good!")
