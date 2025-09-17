# MedAssist – Task 5: Safe NL → SQL with Gemini

This project is part of the **MedAssist GenAI Rollout**.
It implements **Task 5: Safe Natural Language to SQL Pipeline**, with the following features:

* ✅ Converts **natural language questions** into **safe SQL queries**.
* ✅ Uses **Google Gemini API** (doctor-friendly summaries).
* ✅ Falls back to a **Mock LLM** for offline/testing.
* ✅ Provides both **structured JSON output** (for automation) and **doctor-friendly explanations**.
* ✅ Includes both a **FastAPI backend** and a **Gradio demo UI**.
* ✅ Built with **safety guards** against SQL injection and destructive queries.

---

## 📂 Repository Structure

```
task-05-sql-qa/
│── create_db.py        # Build hospital.db with sample patient, labs, and visits data
│── sql_qa_safe.py      # Safe NL→SQL pipeline with Gemini + Mock fallback
│── fastapi_app.py      # FastAPI API for automation
│── gradio_demo.py      # Gradio demo UI for doctors/teachers
│── requirements.txt    # Python dependencies
│── README.md           # Documentation
│── .env.example        # Example environment config (NO real keys)
│── hospital.db         # (Optional) Prebuilt SQLite DB (else run create_db.py)
│
├── .gitignore          # Ignore .env, venv, pycache, etc.
```

---

## ⚙️ Setup Instructions

### 1. Clone Repo

```bash
git clone https://github.com/your-username/task-05-sql-qa.git
cd task-05-sql-qa
```

### 2. Create Virtual Environment

```bash
python -m venv .venv
```

Activate it:

* Windows: `.\.venv\Scripts\activate`
* Mac/Linux: `source .venv/bin/activate`

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy `.env.example` → `.env` and add your **Gemini API key**:

```ini
GEMINI_API_KEY=your_real_key_here
DB_PATH=hospital.db
MAX_ROWS=200
```

### 5. Create the Database

```bash
python create_db.py
```

This will create `hospital.db` with mock hospital data.

---

## 🚀 How to Run

### ▶️ CLI Mode (quick test)

```bash
python sql_qa_safe.py "List ICU patients with SpO2 < 90"
```
<img width="1660" height="465" alt="Screenshot 2025-09-17 204937" src="https://github.com/user-attachments/assets/378dd8e2-4973-4936-9464-30c0dce47e10" />

---

### ▶️ FastAPI Mode

Run server:

```bash
uvicorn fastapi_app:app --reload
```

* Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
* Health check: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

Example query (cURL):

```bash
curl -X POST "http://127.0.0.1:8000/query" ^
     -H "Content-Type: application/json" ^
     -d "{\"question\": \"List ICU patients with SpO2 < 90\"}"
```
<img width="2098" height="1294" alt="Screenshot 2025-09-17 205405" src="https://github.com/user-attachments/assets/59973b73-0b71-4298-ba77-9f90f40dbbb5" />
<img width="1915" height="835" alt="Screenshot 2025-09-17 205438" src="https://github.com/user-attachments/assets/de72f4d8-82a2-4b76-ba2f-21c6925ff76a" />

---

### ▶️ Gradio Demo (doctor-friendly UI)

```bash
python gradio_demo.py
```

Then open [http://127.0.0.1:7860](http://127.0.0.1:7860) in your browser.

---

## 🧪 Example Queries

* `List ICU patients with SpO2 < 90`
* `How many cardiology visits were recorded in the last 30 days?`
* `List patients with glucose above 200`

<img width="2048" height="1039" alt="Screenshot 2025-09-17 205213" src="https://github.com/user-attachments/assets/1fbaa02f-632e-4ca1-89e6-b3c2e61979a8" />

---

## 🛡 Safety Features

* Only allows **single SELECT queries**
* Rejects `UPDATE`, `DELETE`, `DROP`, `INSERT`, etc.
* Enforces `LIMIT` to prevent large result sets
* Falls back gracefully if Gemini API not available

---

