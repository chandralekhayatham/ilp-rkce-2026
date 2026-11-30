from flask import Flask, request, redirect, session
import sqlite3
from pathlib import Path
from markupsafe import escape

app = Flask(__name__)
app.secret_key = "change-this-key-before-deployment"
DB_FILE = Path(__file__).with_name("database.db")


def connect_db():
    return sqlite3.connect(DB_FILE)


def create_table():
    with connect_db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT NOT NULL)")
        con.execute("INSERT OR IGNORE INTO users VALUES (?, ?)", ("rajeev", "ilp123"))


def get_users():
    with connect_db() as con:
        return con.execute("SELECT username FROM users ORDER BY username").fetchall()


def page(content):
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Student Login</title><style>
    body{{font-family:Arial,sans-serif;background:#f2f5fa;margin:0;padding:30px;color:#243044}}
    .card{{max-width:430px;margin:18px auto;background:white;padding:24px;border-radius:12px;box-shadow:0 3px 14px #0001}}
    input,button{{box-sizing:border-box;width:100%;padding:12px;margin:8px 0;border:1px solid #ccd3df;border-radius:7px}}
    button{{background:#3157a4;color:white;border:0;cursor:pointer}}.message{{padding:10px;background:#eef5ff;border-radius:7px}}
    </style></head><body>{content}</body></html>'''


@app.route("/")
def home():
    username = session.get("username")
    if username:
        content = f'<div class="card"><h1>Student Login</h1><h2>Welcome, {escape(username)}!</h2><p>You are logged in.</p><a href="/logout">Logout</a></div>'
    else:
        message = session.pop("message", "")
        content = f'''<div class="card"><h1>Student Login</h1><p class="message">{escape(message)}</p>
        <form method="post" action="/login"><input name="username" placeholder="Username" required>
        <input name="password" type="password" placeholder="Password" required><button type="submit">Login</button></form></div>
        <div class="card"><h2>New here? Sign up</h2><form method="post" action="/register">
        <input name="username" placeholder="New username" required><input name="password" type="password" placeholder="New password (6+ characters)" required>
        <button type="submit">Sign up</button></form><p>Demo login: rajeev / ilp123</p></div>'''
    return page(content)


@app.post("/login")
def login():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    with connect_db() as con:
        user = con.execute("SELECT password FROM users WHERE username = ?", (username,)).fetchone()
    if user and user[0] == password:
        session["username"] = username
        session.pop("message", None)
    else:
        session["message"] = "Username or password is incorrect."
    return redirect("/")


@app.post("/register")
def register():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    if not username:
        session["message"] = "Please enter a username."
    elif len(password) < 6:
        session["message"] = "Password must contain at least 6 characters."
    else:
        try:
            with connect_db() as con:
                con.execute("INSERT INTO users VALUES (?, ?)", (username, password))
            session["message"] = "Account created. You can now log in."
        except sqlite3.IntegrityError:
            session["message"] = "That username is already taken."
    return redirect("/")


@app.get("/logout")
def logout():
    session.pop("username", None)
    session["message"] = "You have logged out."
    return redirect("/")


if __name__ == "__main__":
    create_table()
    print("Open http://localhost:5001")
    app.run(port=5001, debug=True)
