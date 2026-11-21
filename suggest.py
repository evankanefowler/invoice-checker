"""Ask Claude for a suggestion about each validation problem in the staging table.

Suggestions are for a human reviewer, never automatic fixes. Bad or missing model
output becomes None plus a warning, never a guessed suggestion.
"""
import json

import anthropic
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, ValidationError

from check_invoices import check_staging, format_problem

load_dotenv()  # puts ANTHROPIC_API_KEY from .env into the environment

SYSTEM_PROMPT = """You are an invoice analyst reviewing invoices that failed automated validation checks.
A finance user reads your output and decides what to do.

You will receive one validation problem and the invoice row(s) involved, as JSON.

Rules:
- Never invent, guess, or calculate a value that isn't directly supported by the data provided.
  If the correct value can't be determined, say so and set value_recoverable to false.
- Your answer is a suggestion for a human reviewer, not an automatic fix.
- Use accounting knowledge where relevant: a negative amount may indicate a credit memo;
  duplicate invoice numbers with different customers may indicate a numbering error.
- Keep likely_cause and next_step to one sentence each.

Respond with only a JSON object in exactly this shape, and no other text:
{"likely_cause": string, "next_step": string, "value_recoverable": boolean}"""


class Suggestion(BaseModel):
    # strict: "false" is rejected rather than converted; forbid: extra keys are rejected
    model_config = ConfigDict(strict=True, extra="forbid")

    likely_cause: str
    next_step: str
    value_recoverable: bool


def suggest_fix(problem: dict, rows: list[dict]) -> Suggestion | None:
    # All Anthropic-specific code stays in this function so the provider can be swapped.
    user_message = json.dumps({"problem": problem, "rows": rows}, indent=2)
    try:
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
        response = client.messages.create(
            model="claude-haiku-5-5",
            max_tokens=600,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
    except anthropic.APIError as e:
        print(f"Warning: API call failed ({type(e).__name__}: {e.message})")
        return None

    if response.stop_reason != "end_turn":
        print(f"Warning: response stopped early (stop_reason={response.stop_reason})")
        return None

    text = "".join(block.text for block in response.content if block.type == "text")
    try:
        return Suggestion.model_validate_json(text)
    except ValidationError:
        print("Warning: response was not valid JSON in the expected shape")
        return None


def staging_rows():
    with psycopg.connect("dbname=invoice_checker", row_factory=dict_row) as conn:
        return conn.execute(
            "SELECT id, invoice_number, customer, amount, invoice_date, raw_line"
            " FROM tb_invoice_staging ORDER BY id"
        ).fetchall()


def rows_for_problem(problem, all_rows):
    # A duplicate involves every row with that invoice number; other problems, just their row
    if problem["kind"] == "duplicate":
        return [r for r in all_rows if r["invoice_number"] == problem["invoice_number"]]
    return [r for r in all_rows if r["id"] == problem["row_id"]]


if __name__ == "__main__":
    problems = check_staging()
    all_rows = staging_rows()

    for p in problems:
        rows = rows_for_problem(p, all_rows)

        print(format_problem(p))
        suggestion = suggest_fix(p, rows)
        if suggestion is None:
            print("  (no suggestion)")
        else:
            print(f"  Likely cause: {suggestion.likely_cause}")
            print(f"  Next step: {suggestion.next_step}")
            print(f"  Value recoverable: {'yes' if suggestion.value_recoverable else 'no'}")
        print()
