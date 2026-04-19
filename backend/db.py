import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "career_ops.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # dict-like access
    return conn


def init_db():
    DB_PATH.parent.mkdir(exist_ok=True)

    conn = get_connection()
    c = conn.cursor()

    # 🔥 resumes table (JSON content + versioning)
    c.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            content TEXT,  -- JSON string
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            base_resume_id INTEGER,
            default_resume BOOLEAN DEFAULT 0,
            FOREIGN KEY (base_resume_id) REFERENCES resumes(id)
        )
    """)

    # 🔥 applications table (linked to resume)
    c.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            role TEXT,
            job_description TEXT,
            evaluation_score REAL,
            evaluation_grade TEXT,
            resume_id INTEGER,
            status TEXT DEFAULT 'pending',
            applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (resume_id) REFERENCES resumes(id)
        )
    """)

    conn.commit()
    conn.close()


# --- helper functions (useful for your flow) ---

def insert_resume(name, content_json, base_resume_id=None, is_default=False):
    conn = get_connection()
    c = conn.cursor()

    # Check if this is the first resume
    c.execute("SELECT COUNT(*) FROM resumes")
    count = c.fetchone()[0]
    
    # Auto-set as default if it's the first one
    actual_default = 1 if (is_default or count == 0) else 0

    c.execute("""
        INSERT INTO resumes (name, content, base_resume_id, default_resume)
        VALUES (?, ?, ?, ?)
    """, (name, content_json, base_resume_id, actual_default))

    conn.commit()
    resume_id = c.lastrowid
    conn.close()
    return resume_id


def get_all_resumes():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM resumes ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return rows


def set_default_resume(resume_id):
    conn = get_connection()
    c = conn.cursor()
    try:
        # Reset all
        c.execute("UPDATE resumes SET default_resume = 0")
        # Set new default
        c.execute("UPDATE resumes SET default_resume = 1 WHERE id = ?", (resume_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_default_resume():
    conn = get_connection()
    c = conn.cursor()
    # Get the one marked default_resume = 1
    c.execute("SELECT * FROM resumes WHERE default_resume = 1 LIMIT 1")
    row = c.fetchone()
    conn.close()
    return row


def insert_application(company, role, job_description,
                       score=None, grade=None, resume_id=None):
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        INSERT INTO applications (
            company, role, job_description,
            evaluation_score, evaluation_grade, resume_id
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (company, role, job_description, score, grade, resume_id))

    conn.commit()
    app_id = c.lastrowid
    conn.close()
    return app_id


def get_resume(resume_id):
    conn = get_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))
    row = c.fetchone()

    conn.close()
    return row


def get_all_applications():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        SELECT a.*, r.name as resume_name
        FROM applications a
        LEFT JOIN resumes r ON a.resume_id = r.id
        ORDER BY a.applied_date DESC
    """)

    rows = c.fetchall()
    conn.close()
    return rows