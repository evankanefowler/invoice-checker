from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from check_invoices import check_staging

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET"],
)


@app.get("/check")
def check():
    problems = check_staging()
    return {"problem_count": len(problems), "problems": problems}