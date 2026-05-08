import sqlite3
import json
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
            job_key TEXT UNIQUE, -- Indeed jk or unique hash
            company TEXT,
            role TEXT,
            job_description TEXT,
            indeed_url TEXT,
            evaluation_score REAL,
            evaluation_grade TEXT,
            evaluation_summary TEXT,
            evaluation_advice TEXT,
            evaluation_criteria TEXT, -- JSON string
            tailored_resume TEXT,     -- JSON string (the optimized CV)
            resume_id INTEGER,        -- The base resume used
            status TEXT DEFAULT 'evaluated', -- evaluated, applied, ignored
            applied_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            notes TEXT,
            FOREIGN KEY (resume_id) REFERENCES resumes(id)
        )
    """)

    # --- AUTO MIGRATION (Add missing columns) ---
    c.execute("PRAGMA table_info(applications)")
    existing_cols = [row[1] for row in c.fetchall()]
    
    required_cols = [
        ('job_key', 'TEXT UNIQUE'),
        ('indeed_url', 'TEXT'),
        ('apply_url', 'TEXT'),
        ('evaluation_summary', 'TEXT'),
        ('evaluation_advice', 'TEXT'),
        ('evaluation_criteria', 'TEXT'),
        ('tailored_resume', 'TEXT'),
        ('updated_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
    ]

    for col_name, col_type in required_cols:
        if col_name not in existing_cols:
            try:
                print(f"[DB] Migrating: Adding {col_name} to applications")
                c.execute(f"ALTER TABLE applications ADD COLUMN {col_name} {col_type.split(' UNIQUE')[0]}")
            except Exception as e:
                print(f"[DB] Migration failed for {col_name}: {e}")

    conn.commit()
    conn.close()

# --- Job/Application Helpers ---

def check_job_exists(job_key):
    """Returns True if the job has already been processed."""
    if not job_key: return False
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT 1 FROM applications WHERE job_key = ?", (job_key,))
    exists = c.fetchone() is not None
    conn.close()
    return exists

def insert_application(company, role, job_description, job_key=None, indeed_url=None, apply_url=None,
                       score=None, grade=None, summary=None, advice=None, criteria=None,
                       tailored_resume=None, resume_id=None, status='evaluated'):
    conn = get_connection()
    c = conn.cursor()

    criteria_json = json.dumps(criteria) if criteria else None
    tailored_json = json.dumps(tailored_resume) if tailored_resume else None

    try:
        c.execute("""
            INSERT INTO applications (
                company, role, job_description, job_key, indeed_url, apply_url,
                evaluation_score, evaluation_grade, evaluation_summary,
                evaluation_advice, evaluation_criteria, tailored_resume,
                resume_id, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (company, role, job_description, job_key, indeed_url, apply_url,
              score, grade, summary, advice, criteria_json, tailored_json,
              resume_id, status))
        conn.commit()
        app_id = c.lastrowid
    except sqlite3.IntegrityError:
        app_id = None
    finally:
        conn.close()
    return app_id

def update_application_status(app_id, status):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE applications SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (status, app_id))
    conn.commit()
    conn.close()

def get_all_applications():
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT a.*, r.name as resume_name
        FROM applications a
        LEFT JOIN resumes r ON a.resume_id = r.id
        ORDER BY a.updated_at DESC
    """)
    rows = c.fetchall()
    conn.close()
    return rows

# --- Resume Helpers ---

def insert_resume(name, content_json, base_resume_id=None, is_default=False):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM resumes")
    count = c.fetchone()[0]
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
        c.execute("UPDATE resumes SET default_resume = 0")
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
    c.execute("SELECT * FROM resumes WHERE default_resume = 1 LIMIT 1")
    row = c.fetchone()
    conn.close()
    return row

def get_resume(resume_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM resumes WHERE id = ?", (resume_id,))
    row = c.fetchone()
    conn.close()
    return row
