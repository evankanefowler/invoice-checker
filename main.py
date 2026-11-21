from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict

from check_invoices import check_staging
from suggest import Suggestion, rows_for_problem, staging_rows, suggest_fix

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class SuggestRequest(BaseModel):
    # strict: a row_id of "4" is rejected rather than converted
    model_config = ConfigDict(strict=True)

    row_id: int
    kind: str


@app.get("/check")
def check():
    problems = check_staging()
    return {"problem_count": len(problems), "problems": problems}


@app.post("/suggest", response_model=Suggestion)
def suggest(request: SuggestRequest):
    problems = check_staging()
    match = next(
        (p for p in problems if p["row_id"] == request.row_id and p["kind"] == request.kind),
        None,
    )
    if match is None:
        raise HTTPException(status_code=404, detail="No matching problem")

    suggestion = suggest_fix(match, rows_for_problem(match, staging_rows()))
    if suggestion is None:
        # suggest_fix already printed the detailed warning to the server log
        raise HTTPException(status_code=502, detail="Could not get a suggestion")
    return suggestion
