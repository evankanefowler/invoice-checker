# Invoice Checker

## What this is
A tiny Python script that reads invoices from a CSV file and flags problems
(missing amounts, duplicate invoice numbers, bad dates), plus a loader that copies
the CSV into a local Postgres staging table. The same checks run on the CSV (CLI)
or the staging table (`/check` endpoint). The `/suggest` endpoint (a "Suggest fix" button
per row) asks Claude for a fix suggestion for one problem. This is a learning project.

## Stack
- Python 3 in a virtual environment (.venv)
- FastAPI for the web server
- frontend/: React + TypeScript (Vite) on localhost:5173, calls the API's `/check`
- psycopg for talking to Postgres (allowed)
- anthropic for the Claude API, python-dotenv for loading .env (allowed)
- Don't add other pip packages unless I ask.

## Data rules
- Staging tables store source data exactly as received. Never clean, pad or fix data when
  loading; validation is check_invoices.py's job. Ask before transforming data.

## How to work with me
- I'm learning. Make one small change at a time.
- After each change, explain what you did and why in plain language.
- Ask before creating files or adding anything I didn't ask for.
- Keep CLAUDE.md current when the project changes.

## Commands
- Run: `.venv/bin/python check_invoices.py`
- Run server: `uvicorn main:app --reload` (activate .venv first)
- Run frontend: `cd frontend && npm run dev`
- DB setup (once): `createdb invoice_checker && psql -d invoice_checker -f schema.sql`
- Load staging: `.venv/bin/python load_staging.py` (empties tb_invoice_staging, then loads invoices.csv)
- Suggest fixes: `.venv/bin/python suggest.py` (calls the Claude API once per problem)