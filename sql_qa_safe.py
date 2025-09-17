"""
sql_qa_safe.py
Safe NL -> SQL -> execute -> summarize pipeline.

Usage:
    from sql_qa_safe import SqlQaEngine
    engine = SqlQaEngine(db_path="hospital.db", use_mock_llm=True)
    resp = engine.answer("List all patients in ICU with SpO2 < 90 in the last 7 days.")
"""

import os
import re
import sqlite3
import json
from dotenv import load_dotenv
load_dotenv()
from typing import List, Tuple, Dict, Any

DB_PATH_DEFAULT = "hospital.db"
MAX_ROWS = int(os.getenv("MAX_ROWS", "200"))  # max rows returned to user
DEFAULT_LIMIT = 100

# ------------------------------------------------------------------------
# LLM Adapters
# ------------------------------------------------------------------------
class MockLLM:
    """
    Deterministic rule-based mock LLM for offline testing.
    """
    def __call__(self, prompt: str) -> str:
        q = prompt.lower()
        if "sp02" in q or "spo2" in q:
            return ("SELECT p.id, p.name, p.ward, l.result_value AS spo2, l.date "
                    "FROM patients p JOIN labs l ON p.id = l.patient_id "
                    "WHERE l.test_name IN ('SpO2','spo2') AND p.ward = 'ICU' "
                    "ORDER BY l.date DESC LIMIT 100")
        if "cardiology" in q and "visits" in q:
            return ("SELECT COUNT(*) as cardiology_visits FROM visits "
                    "WHERE department = 'Cardiology' "
                    "AND date >= datetime('now', '-30 days')")
        if "glucose" in q and "above" in q:
            return ("SELECT p.id, p.name, MAX(l.date) as last_date, l.result_value as glucose "
                    "FROM patients p JOIN labs l ON p.id = l.patient_id "
                    "WHERE l.test_name = 'Glucose' AND l.result_value > 200 "
                    "GROUP BY p.id LIMIT 100")
        return "SELECT id, name, age, gender, ward FROM patients LIMIT 20"


class RealLLM:
    """
    Wrapper for Google Gemini via google-generativeai.
    Cleans up SQL output before returning.
    """
    def __init__(self, api_key: str = None):
        import google.generativeai as genai

        api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set in environment or .env file")

        # Configure Gemini
        genai.configure(api_key=api_key)

        # Create model
        self.model = genai.GenerativeModel("gemini-1.5-flash")
        print("[INFO] Using Gemini LLM")

    def __call__(self, prompt: str) -> str:
        resp = self.model.generate_content(prompt)
        sql = resp.text.strip()

        # --- Cleanup Gemini output ---
        sql = sql.replace("```sql", "").replace("```", "").strip()
        if sql.endswith(";"):
            sql = sql[:-1].strip()

        return sql

# ------------------------------------------------------------------------
# SQL safety helpers
# ------------------------------------------------------------------------
_sql_forbidden_patterns = [
    r";", r"\bupdate\b", r"\binsert\b", r"\bdelete\b", r"\bdrop\b", r"\balter\b",
    r"\battach\b", r"\bpragma\b", r"\bcreate\b", r"\breplace\b"
]
_sql_forbidden_re = re.compile("|".join(_sql_forbidden_patterns), re.IGNORECASE)

def is_safe_sql(sql_text: str) -> bool:
    if not sql_text:
        return False
    s = sql_text.strip()
    if ";" in s:
        return False
    if not re.match(r"^\s*select\b", s, re.IGNORECASE):
        return False
    if _sql_forbidden_re.search(s):
        return False
    if s.count("(") != s.count(")"):
        return False
    return True

def enforce_limit(sql_text: str, max_rows: int = DEFAULT_LIMIT) -> str:
    sql = sql_text.strip().rstrip(";")
    m = re.search(r"\blimit\s+(\d+)\b", sql, re.IGNORECASE)
    if m:
        current = int(m.group(1))
        if current > max_rows:
            sql = re.sub(r"(\blimit\s+)(\d+)\b", f"\\1{max_rows}", sql, flags=re.IGNORECASE)
        return sql
    return f"{sql} LIMIT {max_rows}"

# ------------------------------------------------------------------------
# Engine
# ------------------------------------------------------------------------
class SqlQaEngine:
    def __init__(self, db_path: str = DB_PATH_DEFAULT, use_mock_llm: bool = False):
        self.db_path = db_path
        if use_mock_llm:
            self.llm = MockLLM()
            print("[INFO] Using Mock LLM (offline mode)")
        else:
            try:
                self.llm = RealLLM()
            except Exception as e:
                print(f"[WARN] Falling back to Mock LLM because RealLLM failed: {e}")
                self.llm = MockLLM()

    def _build_prompt(self, schema_text: str, question: str) -> str:
        return (
            "You are a strict SQL generator. Given the schema:\n"
            f"{schema_text}\n\n"
            "Translate the question into a single READ-ONLY SQLite SELECT query. "
            "Return ONLY the SQL statement and nothing else. "
            "Do not use UPDATE/DELETE/INSERT/DROP/ALTER/PRAGMA/ATTACH. Use LIMIT where appropriate.\n\n"
            f"Question: {question}\n"
            "SQL:"
        )

    def get_schema_text(self) -> str:
        return (
            "patients(id, name, age, gender, diagnosis, ward)\n"
            "visits(id, patient_id, doctor, department, date)\n"
            "labs(id, patient_id, test_name, result_value, date)"
        )

    def generate_sql(self, question: str) -> str:
        # --- Normalization rules ---
        replacements = {
            "icu": "ICU",
            "spo2": "SpO2",
            "oxygen level": "SpO2",
            "oxygen saturation": "SpO2",
            "sugar": "Glucose",
            "blood sugar": "Glucose",
        }

        normalized_q = question.lower()

        # Apply replacements
        for k, v in replacements.items():
            normalized_q = normalized_q.replace(k, v)

        # Fix spacing around operators
        for op in ["<", ">", "=", "<=", ">="]:
            normalized_q = normalized_q.replace(op, f" {op} ")

        normalized_q = normalized_q.strip()

        # --- Build prompt and call LLM ---
        prompt = self._build_prompt(self.get_schema_text(), normalized_q)
        sql = self.llm(prompt)
        if isinstance(sql, (list, tuple)):
            sql = str(sql[0])
        return sql.strip()


    def run_sql(self, sql: str, enforce_max_rows: int = MAX_ROWS) -> Dict[str, Any]:
        sql = enforce_limit(sql, enforce_max_rows)
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        try:
            cur.execute(sql)
            rows = cur.fetchall()
            columns = rows[0].keys() if rows else [d[0] for d in cur.description] if cur.description else []
            rows_as_lists = [tuple(r) for r in rows]
            return {"sql": sql, "columns": list(columns), "rows": rows_as_lists}
        except Exception as e:
            return {"error": str(e), "sql": sql}
        finally:
            conn.close()

    def summarize_results(self, sql: str, columns: List[str], rows: List[Tuple]) -> str:
        if not rows:
            return "No rows found for the query."

        n = len(rows)
        preview_count = min(5, n)
        header = " | ".join(columns)
        lines = [header]
        for r in rows[:preview_count]:
            lines.append(" | ".join(str(x) for x in r))
        more = f"\n... ({n - preview_count} more rows)" if n > preview_count else ""
        table_preview = f"Query returned {n} rows. Preview:\n" + "\n".join(lines) + more

        # --- If Gemini is active, generate a doctor-friendly summary ---
        if isinstance(self.llm, RealLLM):
            try:
                prompt = (
                    "You are a medical data assistant. "
                    "Summarize the following SQL query results for a doctor in plain English. "
                    "Be concise, accurate, and clear.\n\n"
                    f"SQL: {sql}\n\n"
                    f"Results table:\n{table_preview}\n\n"
                    "Summary:"
                )
                summary = self.llm(prompt)
                return summary
            except Exception as e:
                print(f"[WARN] Gemini summarization failed, using fallback: {e}")
                return table_preview

        # --- Fallback if using MockLLM ---
        return table_preview


    def answer(self, question: str) -> Dict[str, Any]:
        sql = self.generate_sql(question)
        if not is_safe_sql(sql):
            return {"error": "Generated SQL failed safety checks and will not be executed.", "sql": sql}
        result = self.run_sql(sql)
        if "error" in result:
            return result
        summary = self.summarize_results(result["sql"], result["columns"], result["rows"])
        return {
            "sql": result["sql"],
            "columns": result["columns"],
            "rows": result["rows"],
            "summary": summary
        }

# ------------------------------------------------------------------------
# CLI for quick tests
# ------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--db", default=DB_PATH_DEFAULT)
    p.add_argument("--mock", action="store_true", help="Use mock LLM")
    p.add_argument("question", nargs="+")
    args = p.parse_args()
    question = " ".join(args.question)
    engine = SqlQaEngine(db_path=args.db, use_mock_llm=args.mock)
    out = engine.answer(question)
    print(json.dumps(out, indent=2, default=str))
