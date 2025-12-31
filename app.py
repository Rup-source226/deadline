# app.py
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = "change-this-in-production"  # use env var in real apps
DB_PATH = "database.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS deadlines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course TEXT NOT NULL,
            title TEXT NOT NULL,
            due_at TEXT NOT NULL,
            notes TEXT,
            completed INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/")
@login_required
def index():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM deadlines WHERE user_id = ? AND completed = 0 ORDER BY due_at ASC", (session["user_id"],))
    upcoming = c.fetchall()
    c.execute("SELECT * FROM deadlines WHERE user_id = ? AND completed = 1 ORDER BY due_at DESC", (session["user_id"],))
    completed = c.fetchall()
    conn.close()
    return render_template("index.html", upcoming=upcoming, completed=completed, user_name=session.get("user_name"))

@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        course = request.form.get("course", "").strip()
        title = request.form.get("title", "").strip()
        due_date = request.form.get("due_date", "").strip()
        due_time = request.form.get("due_time", "").strip()
        notes = request.form.get("notes", "").strip()

        if not (course and title and due_date and due_time):
            return render_template("add.html", error="All fields except notes are required.", user_name=session.get("user_name"))

        try:
            dt = datetime.strptime(f"{due_date} {due_time}", "%Y-%m-%d %H:%M")
        except ValueError:
            return render_template("add.html", error="Invalid date/time format.", user_name=session.get("user_name"))

        conn = get_db()
        c = conn.cursor()
        c.execute("""
            INSERT INTO deadlines (user_id, course, title, due_at, notes, completed)
            VALUES (?, ?, ?, ?, ?, 0)
        """, (session["user_id"], course, title, dt.strftime("%Y-%m-%d %H:%M"), notes))
        conn.commit()
        conn.close()
        return redirect(url_for("index"))
    return render_template("add.html", user_name=session.get("user_name"))

@app.route("/complete/<int:deadline_id>", methods=["POST"])
@login_required
def complete(deadline_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("UPDATE deadlines SET completed = 1 WHERE id = ? AND user_id = ?", (deadline_id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/delete/<int:deadline_id>", methods=["POST"])
@login_required
def delete(deadline_id):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM deadlines WHERE id = ? AND user_id = ?", (deadline_id, session["user_id"]))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

@app.route("/api/upcoming")
@login_required
def api_upcoming():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT id, course, title, due_at FROM deadlines WHERE user_id = ? AND completed = 0 ORDER BY due_at ASC", (session["user_id"],))
    rows = c.fetchall()
    conn.close()
    data = [{"id": r["id"], "course": r["course"], "title": r["title"], "due_at": r["due_at"]} for r in rows]
    return jsonify(data)

# Auth routes
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = c.fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("index"))
        return render_template("login.html", error="Invalid email or password.")
    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not (name and email and password):
            return render_template("signup.html", error="All fields are required.")
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE email = ?", (email,))
        exists = c.fetchone()
        if exists:
            conn.close()
            return render_template("signup.html", error="Email already registered.")
        password_hash = generate_password_hash(password)
        c.execute("INSERT INTO users (email, name, password_hash, created_at) VALUES (?, ?, ?, ?)",
                  (email, name, password_hash, datetime.utcnow().isoformat()))
        conn.commit()
        conn.close()
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)