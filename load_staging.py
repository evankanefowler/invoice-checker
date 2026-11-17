"""Load invoices.csv into tb_invoice_staging exactly as received.

Staging stores source data unchanged: no cleaning, padding or fixing.
Validation is check_invoices.py's job.

Assumptions (not handled on purpose):
- One CSV row per physical line. A quoted field containing a newline would be split.
- Rows with more than 4 fields are loaded as-is; the extra values live only in raw_line.
"""
import csv

import psycopg

CSV_FILE = "invoices.csv"
COLUMNS = 4  # invoice_number, customer, amount, invoice_date


def read_rows(path):
    rows = []
    # newline="" keeps every character, including any \r, exactly as in the file
    with open(path, newline="", encoding="utf-8") as f:
        next(f)  # skip the header line
        for line in f:
            raw_line = line.removesuffix("\n").removesuffix("\r")
            fields = next(csv.reader([raw_line]), [])
            # Fields the row doesn't have become None (NULL); present-but-empty stay ""
            parsed = (fields + [None] * COLUMNS)[:COLUMNS]
            rows.append((*parsed, raw_line))
    return rows


def load(rows):
    # One transaction: if anything fails, the table keeps its old contents
    with psycopg.connect("dbname=invoice_checker") as conn:
        conn.execute("TRUNCATE tb_invoice_staging RESTART IDENTITY")
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO tb_invoice_staging"
                " (invoice_number, customer, amount, invoice_date, raw_line)"
                " VALUES (%s, %s, %s, %s, %s)",
                rows,
            )


if __name__ == "__main__":
    rows = read_rows(CSV_FILE)
    load(rows)
    print(f"Loaded {len(rows)} row(s) into tb_invoice_staging")
