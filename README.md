# Invoice Checker

[![Tests](https://github.com/evankanefowler/invoice-checker/actions/workflows/tests.yml/badge.svg)](https://github.com/evankanefowler/invoice-checker/actions/workflows/tests.yml)

![Invoice Checker web app: problems table with an AI-suggested fix for a duplicate invoice](docs/screenshot.png)

Invoice Checker loads invoices from a CSV file into a Postgres staging table, checks them
against six deterministic rules, and lists the problems in a small web app. For any one
problem, you can ask Claude for a suggested likely cause and next step.

## What it checks

| Kind | Flagged when |
| --- | --- |
| `missing_amount` | The amount is blank. |
| `duplicate` | The invoice number already appeared on an earlier row (the later row is flagged). |
| `bad_date` | The date is not a real calendar date in `YYYY-MM-DD` format. |
| `missing_fields` | The row has fewer fields than the header. The row's other checks are skipped. |
| `invalid_amount` | After removing a leading `$` and thousands commas, the amount is not a finite number. |
| `non_positive_amount` | The amount is zero or negative. |

**Suggest fix.** Each problem row in the web app has a "Suggest fix" button. Clicking it calls
`POST /suggest`, which sends that problem and its row to `claude-haiku-5-5`. For a duplicate,
it sends every row with that invoice number. The model returns `likely_cause`, `next_step`
and `value_recoverable`, and the app shows them under that row. A suggestion is for a human
reviewer; nothing is changed automatically.

## Tech stack

- Python 3.15, FastAPI, pydantic
- PostgreSQL, psycopg 3
- Anthropic Python SDK, python-dotenv
- React 19, TypeScript, Vite
- pytest
- GitHub Actions: runs pytest, and lints and builds the frontend

## Setup and run

**1. Python environment**

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

For running tests, install `requirements-dev.txt` instead. It includes `requirements.txt`
plus pytest.

**2. Database** (needs a local Postgres server)

```sh
createdb invoice_checker && psql -d invoice_checker -f schema.sql
.venv/bin/python load_staging.py
```

`load_staging.py` empties `tb_invoice_staging`, then loads `invoices.csv`.

**3. API key.** Create a `.env` file in the repo root:

```
ANTHROPIC_API_KEY=your-key-here
```

`.env` is in `.gitignore`; never commit it. The key is only needed for suggestions.

**4. API server** (activate .venv first)

```sh
uvicorn main:app --reload
```

**5. Frontend**

```sh
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The API allows browser requests only from that exact origin.

**Other commands**

```sh
.venv/bin/python check_invoices.py   # check invoices.csv directly and print the problems
.venv/bin/python suggest.py          # suggest fixes for every problem (one Claude API call each)
.venv/bin/pytest -v                  # run the tests
```

## Example output

`GET /check` on the sample data in `invoices.csv`:

```json
{
  "problem_count": 7,
  "problems": [
    {"label": "Row 2", "row_id": 2, "invoice_number": "INV-002", "kind": "missing_amount", "value": null},
    {"label": "Row 3", "row_id": 3, "invoice_number": "INV-003", "kind": "bad_date", "value": "2026-13-45"},
    {"label": "Row 4", "row_id": 4, "invoice_number": "INV-002", "kind": "duplicate", "value": null},
    {"label": "Row 6", "row_id": 6, "invoice_number": "INV-006", "kind": "missing_fields", "value": null},
    {"label": "Row 7", "row_id": 7, "invoice_number": "INV-007", "kind": "invalid_amount", "value": "abc"},
    {"label": "Row 9", "row_id": 9, "invoice_number": "INV-009", "kind": "non_positive_amount", "value": "0"},
    {"label": "Row 10", "row_id": 10, "invoice_number": "INV-010", "kind": "non_positive_amount", "value": "-50.00"}
  ]
}
```

`check_invoices.py` reports the same problems as text, labelled by CSV line number
(for example `Line 3: INV-002 is missing an amount`).

## Design decisions

**Staging stores data exactly as received.** `load_staging.py` does not clean, pad or fix
anything.
- Each row keeps the original CSV line in `raw_line`.
- A field the row doesn't have is stored as NULL. A field that is present but empty is
  stored as `''`.
- The load empties and refills the table in one transaction, so it is safe to rerun.

Validation is the checker's job, not the loader's.

**Rules decide; the LLM only suggests.** All six checks are plain Python, with no model
involved. The model's answer must be a JSON object that matches a strict pydantic model:
- `"false"` is not accepted as a boolean.
- Extra keys are rejected.
- Invalid JSON is rejected.

Anything else, including an API error or a cut-off response, gives no suggestion (a 502 from
the API) rather than a guess. The system prompt tells the model never to invent, guess or
calculate values that aren't in the data.

**Suggestions are on demand.** `POST /suggest` handles one problem per click, and nothing
calls it automatically, so API cost stays under the user's control.

## Next steps

- Flag rows that have more fields than the header. Today the extra fields are ignored by the
  checks, and the loader keeps them only in `raw_line`.
- Detect gaps in invoice-number sequences.
- Cache and rate-limit suggestions.
- Run Postgres in CI, so the staging loader, `check_staging()` and the API endpoints can be
  tested. CI currently tests only the row checks.
