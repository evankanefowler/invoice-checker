from fastapi import FastAPI
from check_invoices import check_staging

app = FastAPI()


@app.get("/check")
def check():
    problems = check_staging()
    return {"problem_count": len(problems), "problems": problems}