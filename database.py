"""SQLite storage and authentication helpers for CivicEye AI."""
import hashlib
import os
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "civiceye.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'citizen',
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            priority TEXT NOT NULL,
            ai_reason TEXT,
            image_path TEXT,
            status TEXT NOT NULL DEFAULT 'Submitted',
            created_at TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        existing = conn.execute("SELECT id FROM users WHERE username=?", ("admin",)).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO users(full_name,username,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                ("CivicEye Administrator", "admin", hash_password("Admin@123"), "admin", datetime.now().isoformat(timespec="seconds")),
            )


def create_user(full_name, username, password):
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO users(full_name,username,password_hash,role,created_at) VALUES(?,?,?,?,?)",
                (full_name.strip(), username.strip().lower(), hash_password(password), "citizen", datetime.now().isoformat(timespec="seconds")),
            )
        return True, "Account created successfully. Please log in."
    except sqlite3.IntegrityError:
        return False, "This username already exists. Please choose another."


def authenticate(username, password):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username=? AND password_hash=?",
            (username.strip().lower(), hash_password(password)),
        ).fetchone()
    return dict(row) if row else None


def add_complaint(user_id, category, description, location, latitude, longitude, priority, ai_reason, image_path):
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO complaints(ticket_id,user_id,category,description,location,latitude,longitude,priority,ai_reason,image_path,status,created_at)
               VALUES('PENDING',?,?,?,?,?,?,?,?,?,'Submitted',?)""",
            (user_id, category, description, location, latitude, longitude, priority, ai_reason, image_path, datetime.now().isoformat(timespec="seconds")),
        )
        complaint_id = cur.lastrowid
        ticket_id = f"CE-{datetime.now():%y%m%d}-{complaint_id:04d}"
        conn.execute("UPDATE complaints SET ticket_id=? WHERE id=?", (ticket_id, complaint_id))
    return ticket_id


def get_user_complaints(user_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY id DESC", (user_id,)).fetchall()


def get_all_complaints():
    with get_connection() as conn:
        return conn.execute(
            """SELECT c.*, u.full_name, u.username FROM complaints c
               JOIN users u ON c.user_id=u.id ORDER BY c.id DESC"""
        ).fetchall()


def update_status(complaint_id, status):
    with get_connection() as conn:
        conn.execute("UPDATE complaints SET status=? WHERE id=?", (status, complaint_id))


def get_complaint_by_ticket(ticket_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM complaints WHERE ticket_id=?", (ticket_id.strip().upper(),)).fetchone()
