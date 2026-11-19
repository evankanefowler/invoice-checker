import csv
import math
from datetime import datetime

import psycopg
from psycopg.rows import dict_row

CSV_FILE = "invoices.csv"

# CLI message for each kind of problem
MESSAGES = {
    "duplicate": "{label}: {invoice_number} is a duplicate invoice number",
    "missing_fields": "{label}: {invoice_number} is missing fields",
    "missing_amount": "{label}: {invoice_number} is missing an amount",
    "invalid_amount": "{label}: {invoice_number} has an invalid amount '{value}'",
    "non_positive_amount": "{label}: {invoice_number} has a non-positive amount '{value}'",
    "bad_date": "{label}: {invoice_number} has a bad date '{value}'",
}


def problem(row, kind, value=None):
    # row.get: CSV rows have no row_id key (a None value would trip the missing-fields check)
    return {
        "label": row["label"],
        "row_id": row.get("row_id"),
        "invoice_number": row["invoice_number"],
        "kind": kind,
        "value": value,
    }


def format_problem(p):
    return MESSAGES[p["kind"]].format(**p)


def check_rows(rows):
    """Check rows: dicts with label, invoice_number, customer, amount, invoice_date."""
    problems = []
    seen_numbers = set()

    for row in rows:
        number = row["invoice_number"]

        # Duplicate invoice number (checked first so short rows count too)
        if number in seen_numbers:
            problems.append(problem(row, "duplicate"))
            seen_numbers.add(number)

        # Short row: a missing field is None (from the CSV or NULL from the database)
        if None in row.values():
            problems.append(problem(row, "missing_fields"))
            continue

        # Missing amount
        if not row["amount"].strip():
            problems.append(problem(row, "missing_amount"))

        # Invalid or non-positive amount (allows "$" and thousands commas)
        else:
            amount = row["amount"].strip().removeprefix("$").replace(",", "")
            try:
                value = float(amount)
            except ValueError:
                value = math.nan  # not a number at all; treat like nan
            # isfinite rejects nan and inf, which float() otherwise accepts
            if not math.isfinite(value):
                problems.append(problem(row, "invalid_amount", row["amount"]))
            elif value <= 0:
                problems.append(problem(row, "non_positive_amount", row["amount"]))

        # Bad date (must be YYYY-MM-DD and a real calendar date)
        try:
            datetime.strptime(row["invoice_date"], "%Y-%m-%d")
        except ValueError:
            problems.append(problem(row, "bad_date", row["invoice_date"]))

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
        row["row_id"] = row.pop("id")
        row["label"] = f"Row {row['row_id']}"
    return check_rows(rows)


if __name__ == "__main__":
    problems = check_invoices(CSV_FILE)
    if problems:
        print(f"Found {len(problems)} problem(s):")
        for p in problems:
            print("  -", format_problem(p))
    else:
        print("All invoices look good!")
