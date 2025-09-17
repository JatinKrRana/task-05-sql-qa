"""
gradio_demo.py
Gradio interface to query the SQL QA engine with Gemini summaries.

Run:
    python gradio_demo.py
Then open the local Gradio URL shown in the terminal.
"""
import os
import gradio as gr
from sql_qa_safe import SqlQaEngine

DB_PATH = os.getenv("DB_PATH", "hospital.db")

# Auto-select Gemini if available, else fallback to Mock
engine = SqlQaEngine(db_path=DB_PATH)

def handle(question: str):
    if not question or question.strip() == "":
        return "Please enter a question."

    out = engine.answer(question)

    if "error" in out:
        return f"❌ ERROR: {out['error']}\n\nGenerated SQL:\n{out.get('sql','')}"

    sql = out.get("sql", "")
    summary = out.get("summary", "")
    rows = out.get("rows", [])
    columns = out.get("columns", [])

    # Build a pretty preview table (up to 5 rows)
    if rows:
        # Build Markdown table
        header = "| " + " | ".join(columns) + " |"
        separator = "| " + " | ".join(["---"] * len(columns)) + " |"
        row_lines = ["| " + " | ".join(str(x) for x in r) + " |" for r in rows[:5]]
        preview = "\n".join([header, separator] + row_lines)
        if len(rows) > 5:
            preview += f"\n... ({len(rows)-5} more rows)"
    else:
        preview = "(No rows returned)"

    return (
        f"### ✅ Doctor-Friendly Summary\n"
        f"{summary}\n\n"
        f"---\n"
        f"### 🗄️ Data Preview\n"
        f"{preview}\n\n"
        f"---\n"
        f"### 🔍 Generated SQL\n"
        f"{sql}"
    )

title = "MedAssist — Task 5: NL → SQL with Gemini"
description = (
    "Ask a natural language question about the hospital database. "
    "Gemini provides a doctor-friendly summary, while raw data preview and SQL are shown for transparency."
)

iface = gr.Interface(
    fn=handle,
    inputs=gr.Textbox(lines=2, placeholder="e.g. List ICU patients with SpO2 < 90"),
    outputs="markdown",
    title=title,
    description=description,
    allow_flagging="never",
)

if __name__ == "__main__":
    iface.launch(share=False)
