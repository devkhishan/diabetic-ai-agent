import sqlite3
import json
from datetime import datetime
import os

DB_NAME = "app.db"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Create conversations table
    c.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create appointments table
    c.execute('''
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name TEXT,
            age INTEGER,
            phone_number TEXT,
            appointment_date TEXT,
            appointment_time TEXT,
            concern TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create slots table
    c.execute('''
        CREATE TABLE IF NOT EXISTS slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            is_booked BOOLEAN DEFAULT 0,
            UNIQUE(date, time)
        )
    ''')
    
    # Seed slots if empty
    c.execute('SELECT count(*) FROM slots')
    if c.fetchone()[0] == 0:
        # Seed some data for testing
        today = datetime.now().strftime("%Y-%m-%d")
        seed_slots = [
            (today, "10:00 AM"),
            (today, "11:30 AM"),
            (today, "02:00 PM"),
            (today, "04:30 PM"),
            ("2026-02-16", "09:00 AM"), 
            ("2026-02-16", "11:00 AM")

        ]
        c.executemany('INSERT INTO slots (date, time) VALUES (?, ?)', seed_slots)
        print("Seeded slots.")
    
    conn.commit()
    conn.close()
    print("Database initialized.")

def add_conversation(session_id, role, content):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('INSERT INTO conversations (session_id, role, content) VALUES (?, ?, ?)',
              (session_id, role, content))
    conn.commit()
    conn.close()

def get_conversation_history(session_id):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT role, content FROM conversations WHERE session_id = ? ORDER BY timestamp ASC', (session_id,))
    rows = c.fetchall()
    conn.close()
    return [{"role": row["role"], "content": row["content"]} for row in rows]

def add_appointment(name, age, phone_number, date, time, concern):
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        INSERT INTO appointments (patient_name, age, phone_number, appointment_date, appointment_time, concern)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, age, phone_number, date, time, concern))
    
    # Mark slot as booked
    c.execute('UPDATE slots SET is_booked = 1 WHERE date = ? AND time = ?', (date, time))
    
    conn.commit()
    conn.close()

def get_available_slots():
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT date, time FROM slots WHERE is_booked = 0 ORDER BY date, time')
    rows = c.fetchall()
    conn.close()
    return [{"date": row["date"], "time": row["time"]} for row in rows]

if __name__ == "__main__":
    init_db()
