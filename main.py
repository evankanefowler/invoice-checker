from fastapi import FastAPI
from check_invoices import check_invoices

app = FastAPI()


@app.get("/check")
def check():
    problems = check_invoices("invoices.csv")
    return {"problem_count": len(problems), "problems": problems}