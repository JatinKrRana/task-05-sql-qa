"""
fastapi_app.py
FastAPI API for Task 5 — NL -> SQL -> Gemini Summary

Run:
    uvicorn fastapi_app:app --reload

Endpoints:
  POST /query -> {"question": "..."} returns sql, summary, raw_preview, columns, rows
  GET  /      -> Health check
"""
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sql_qa_safe import SqlQaEngine

DB_PATH = os.getenv("DB_PATH", "hospital.db")

# Auto-select Gemini if available, else fallback to Mock
engine = SqlQaEngine(db_path=DB_PATH)

app = FastAPI(title="MedAssist Task5 - SQL QA API")

class QueryRequest(BaseModel):
    question: str

@app.post("/query")
def query(req: QueryRequest):
    if not req.question or req.question.strip() == "":
        raise HTTPException(status_code=400, detail="Empty question")

    out = engine.answer(req.question)
    if "error" in out:
        raise HTTPException(status_code=400, detail=out["error"])

    rows = [dict(zip(out["columns"], r)) for r in out["rows"]]

    return {
        "sql": out["sql"],
        "summary": out["summary"],        # Gemini doctor-friendly explanation
        "raw_preview": out.get("raw_preview", ""),  # Table preview string
        "columns": out["columns"],
        "rows": rows
    }

@app.get("/")
def root():
    return {
        "status": "ok",
        "note": "Use POST /query with JSON {\"question\":\"...\"}"
    }
