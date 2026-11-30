from flask import Flask, request, redirect
import sqlite3
from pathlib import Path
from markupsafe import escape

app = Flask(__name__)
DB_FILE = Path(__file__).with_name("database.db")


def connect_db():
    return sqlite3.connect(DB_FILE)


def create_tables():
    with connect_db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, name TEXT NOT NULL, balance REAL NOT NULL DEFAULT 0)")
        con.execute("CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, account_id INTEGER, details TEXT NOT NULL)")


def get_account():
    with connect_db() as con:
        return con.execute("SELECT id, name, balance FROM accounts WHERE id = 1").fetchone()


def get_history():
    with connect_db() as con:
        return con.execute("SELECT details FROM transactions WHERE account_id = 1 ORDER BY id DESC").fetchall()


def add_history(details):
    with connect_db() as con:
        con.execute("INSERT INTO transactions (account_id, details) VALUES (1, ?)", (details,))


def page(content):
    return f'''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>My Bank</title><style>
    body{{font-family:Arial,sans-serif;background:#f2f5fa;margin:0;padding:30px;color:#243044}}
    .card{{max-width:500px;margin:18px auto;background:white;padding:24px;border-radius:12px;box-shadow:0 3px 14px #0001}}
    input,button{{box-sizing:border-box;width:100%;padding:12px;margin:8px 0;border:1px solid #ccd3df;border-radius:7px}}
    button{{background:#3157a4;color:white;border:0;cursor:pointer}}.alt{{background:#64748b}}.message{{padding:10px;background:#eef5ff;border-radius:7px}}
    </style></head><body>{content}</body></html>'''


@app.get("/")
def home():
    account = get_account()
    message = request.args.get("message", "")
    if account is None:
        content = f'''<div class="card"><h1>My Bank</h1><p class="message">{escape(message)}</p>
        <h2>Open a new account</h2><form method="post" action="/open"><input name="name" placeholder="Your name" required>
        <button type="submit">Open account</button></form></div>'''
    else:
        account_id, name, balance = account
        history = "".join(f"<li>{escape(row[0])}</li>" for row in get_history()) or "<li>No transactions yet</li>"
        content = f'''<div class="card"><h1>My Bank</h1><p class="message">{escape(message)}</p>
        <p>Account holder: <b>{escape(name)}</b></p><h2>Balance: ₹{balance:.2f}</h2>
        <form method="post" action="/money"><input type="number" step="0.01" min="0.01" name="amount" placeholder="Amount ₹" required>
        <button name="action" value="deposit">Deposit</button><button class="alt" name="action" value="withdraw">Withdraw</button></form>
        <form method="post" action="/interest"><button type="submit">Add 4% interest</button></form>
        <h2>Transaction History</h2><ul>{history}</ul><a href="/close">Close account (start again)</a></div>'''
    return page(content)


@app.post("/open")
def open_account():
    name = request.form.get("name", "").strip() or "Customer"
    with connect_db() as con:
        con.execute("INSERT OR REPLACE INTO accounts (id, name, balance) VALUES (1, ?, 0)", (name,))
        con.execute("DELETE FROM transactions WHERE account_id = 1")
    return redirect("/?message=Account%20opened%20successfully")


@app.post("/money")
def move_money():
    account = get_account()
    action = request.form.get("action", "")
    try:
        amount = float(request.form.get("amount", "0"))
    except ValueError:
        amount = 0
    if account is None:
        message = "Please open an account first."
    elif amount <= 0:
        message = "Enter an amount greater than zero."
    elif action == "withdraw" and amount > account[2]:
        message = "Not enough balance."
    elif action not in ("deposit", "withdraw"):
        message = "Invalid transaction."
    else:
        if action == "deposit":
            new_balance = account[2] + amount
            details = f"Deposited ₹{amount:.2f}"
        else:
            new_balance = account[2] - amount
            details = f"Withdrew ₹{amount:.2f}"
        with connect_db() as con:
            con.execute("UPDATE accounts SET balance = ? WHERE id = 1", (new_balance,))
            con.execute("INSERT INTO transactions (account_id, details) VALUES (1, ?)", (details,))
        message = "Transaction completed successfully."
    return redirect("/?message=" + message.replace(" ", "%20"))


@app.post("/interest")
def interest():
    account = get_account()
    if account is not None:
        new_balance = account[2] + account[2] * 4 / 100
        with connect_db() as con:
            con.execute("UPDATE accounts SET balance = ? WHERE id = 1", (new_balance,))
            con.execute("INSERT INTO transactions (account_id, details) VALUES (1, '4% interest added')")
        message = "4% interest added successfully."
    else:
        message = "Please open an account first."
    return redirect("/?message=" + message.replace(" ", "%20"))


@app.get("/close")
def close_account():
    with connect_db() as con:
        con.execute("DELETE FROM transactions WHERE account_id = 1")
        con.execute("DELETE FROM accounts WHERE id = 1")
    return redirect("/?message=Account%20closed")


if __name__ == "__main__":
    create_tables()
    print("Open http://localhost:5002")
    app.run(port=5002, debug=True)

