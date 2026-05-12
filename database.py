import sqlite3
from datetime import datetime
import os

DB_FILE = 'history.db'

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # Create the evaluations table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            category TEXT,
            score INTEGER,
            timestamp TEXT
        )
    ''')
    conn.commit()
    conn.close()

def save_record(question, category, score):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute('''
        INSERT INTO evaluations (question, category, score, timestamp)
        VALUES (?, ?, ?, ?)
    ''', (question, category, score, timestamp))
    conn.commit()
    conn.close()

def get_all_records():
    if not os.path.exists(DB_FILE):
        return []
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute('SELECT question, category, score, timestamp FROM evaluations ORDER BY id ASC')
    rows = cursor.fetchall()
    conn.close()
    
    records = []
    for row in rows:
        records.append({
            "question": row[0],
            "category": row[1],
            "score": row[2],
            "timestamp": row[3]
        })
    return records
