# Invoice Checker

## What this is
A tiny Python script that reads invoices from a CSV file and flags problems
(missing amounts, duplicate invoice numbers, bad dates). This is a learning project.

## Stack
- Python 3 in a virtual environment (.venv)
- FastAPI for the web server
- Don't add other pip packages unless I ask.

## How to work with me
- I'm learning. Make one small change at a time.
- After each change, explain what you did and why in plain language.
- Ask before creating files or adding anything I didn't ask for.

## Commands
- Run: `python3 check_invoices.py`
- Run server: `uvicorn main:app --reload` (activate .venv first)