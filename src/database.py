import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'jobs.db')

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT,
            location TEXT,
            description TEXT,
            url TEXT,
            salary_min REAL,
            salary_max REAL,
            date_posted TEXT,
            date_collected TEXT DEFAULT CURRENT_TIMESTAMP,
            score REAL,
            score_justification TEXT,
            notified INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def job_exists(job_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM jobs WHERE id = ?', (job_id,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def save_job(job):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO jobs 
        (id, title, company, location, description, url, salary_min, salary_max, date_posted)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        job['id'],
        job['title'],
        job.get('company'),
        job.get('location'),
        job.get('description'),
        job.get('url'),
        job.get('salary_min'),
        job.get('salary_max'),
        job.get('date_posted')
    ))
    conn.commit()
    conn.close()

def get_unscored_jobs():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM jobs WHERE score IS NULL')
    rows = cursor.fetchall()
    conn.close()
    return rows