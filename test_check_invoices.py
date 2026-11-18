from check_invoices import check_rows


def make_row(**changes):
    row = {
        "label": "Row 1",
        "invoice_number": "INV-001",
        "customer": "Acme Corp",
        "amount": "100.00",
        "invoice_date": "2026-10-01",
    }
    row.update(changes)
    return row


def test_valid_row_has_no_problems():
    assert check_rows([make_row()]) == []


def test_missing_amount_is_flagged():
    problems = check_rows([make_row(amount="")])
    assert [p["kind"] for p in problems] == ["missing_amount"]

def test_duplicate_invoice_is_flagged():
    rows = [
        make_row(label="Row 1", invoice_number="INV-001"),
        make_row(label="Row 2", invoice_number="INV-001"),
    ]
    problems = check_rows(rows)
    assert [(p["label"], p["kind"]) for p in problems] == [("Row 2", "duplicate")]

def test_bad_date_is_flagged():
    problems = check_rows([make_row(invoice_date="2026-02-30")])
    assert [p["kind"] for p in problems] == ["bad_date"]