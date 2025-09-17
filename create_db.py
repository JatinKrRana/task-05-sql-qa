
import sqlite3
import random
from faker import Faker
from datetime import datetime, timedelta

DB_PATH = "hospital.db"

def create_schema(conn):
    c = conn.cursor()
    c.executescript("""
    DROP TABLE IF EXISTS labs;
    DROP TABLE IF EXISTS visits;
    DROP TABLE IF EXISTS patients;
    """)
    c.execute("""
    CREATE TABLE patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        gender TEXT,
        diagnosis TEXT,
        ward TEXT
    )
    """)
    c.execute("""
    CREATE TABLE visits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        doctor TEXT,
        department TEXT,
        date TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )
    """)
    c.execute("""
    CREATE TABLE labs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER,
        test_name TEXT,
        result_value REAL,
        date TEXT,
        FOREIGN KEY(patient_id) REFERENCES patients(id)
    )
    """)
    conn.commit()

def populate_data(conn, n_patients=40, n_visits=120, n_labs=200):
    fake = Faker()
    c = conn.cursor()

    wards = ["ICU", "Ward A", "Ward B", "Emergency", "OPD"]
    diagnoses = ["Diabetes", "Hypertension", "Pneumonia", "COPD", "Asthma", "Fracture", "COVID-19", "Heart Failure"]
    genders = ["M", "F", "Other"]

    for _ in range(n_patients):
        c.execute(
            "INSERT INTO patients (name, age, gender, diagnosis, ward) VALUES (?, ?, ?, ?, ?)",
            (fake.name(), random.randint(1, 95), random.choice(genders), random.choice(diagnoses), random.choice(wards))
        )
    conn.commit()

    patient_ids = [row[0] for row in c.execute("SELECT id FROM patients").fetchall()]

    departments = ["Cardiology","Neurology","General","Orthopedics","Pulmonology"]
    for _ in range(n_visits):
        pid = random.choice(patient_ids)
        date = (datetime.now() - timedelta(days=random.randint(0, 180))).isoformat()
        c.execute("INSERT INTO visits (patient_id, doctor, department, date) VALUES (?, ?, ?, ?)",
                  (pid, fake.name(), random.choice(departments), date))

    tests = ["SpO2","Hb","WBC","Platelet","CRP","Sodium","Potassium","Glucose"]
    for _ in range(n_labs):
        pid = random.choice(patient_ids)
        tname = random.choice(tests)
        if tname == "SpO2":
            rv = round(random.uniform(70, 100), 1)
        elif tname == "Glucose":
            rv = round(random.uniform(60, 300), 1)
        else:
            rv = round(random.uniform(3.0, 200.0), 1)
        date = (datetime.now() - timedelta(days=random.randint(0, 180))).isoformat()
        c.execute("INSERT INTO labs (patient_id, test_name, result_value, date) VALUES (?, ?, ?, ?)",
                  (pid, tname, rv, date))

    conn.commit()

def main():
    conn = sqlite3.connect(DB_PATH)
    create_schema(conn)
    populate_data(conn)
    conn.close()
    print(f"Created {DB_PATH} with sample data.")

if __name__ == "__main__":
    main()
