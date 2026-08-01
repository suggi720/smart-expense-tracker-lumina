import os
import sqlite3
from datetime import datetime
from io import BytesIO

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from werkzeug.security import generate_password_hash, check_password_hash

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

import openpyxl
from openpyxl.styles import Font, PatternFill

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "smart-expense-tracker-lumina-secret-key")

DB_PATH = os.getenv("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "database.db"))


CATEGORIES = ["Food & Dining", "Transport", "Bills & Utilities", "Shopping", "Health", "Other"]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            payment_method TEXT,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS income (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            source TEXT NOT NULL,
            notes TEXT,
            date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            monthly_limit REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    cur.execute("SELECT id FROM users LIMIT 1")
    if cur.fetchone() is None:
        cur.execute(
            "INSERT INTO users (name, email, password, created_at) VALUES (?, ?, ?, ?)",
            (
                "Test User",
                "test@example.com",
                generate_password_hash("Password123"),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )

    conn.commit()
    conn.close()


def login_required(view):
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    wrapped.__name__ = view.__name__
    return wrapped


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return render_template("register.html")

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash("An account with this email already exists.", "error")
            return render_template("register.html")

        hashed = generate_password_hash(password)
        conn.execute(
            "INSERT INTO users (name, email, password, created_at) VALUES (?, ?, ?, ?)",
            (name, email, hashed, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        conn.close()
        flash("Account created. Please sign in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db()
    uid = session["user_id"]

    total_expense = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS total FROM expenses WHERE user_id=?", (uid,)
    ).fetchone()["total"]
    total_income = conn.execute(
        "SELECT COALESCE(SUM(amount),0) AS total FROM income WHERE user_id=?", (uid,)
    ).fetchone()["total"]

    category_rows = conn.execute(
        "SELECT category, COALESCE(SUM(amount),0) AS total FROM expenses WHERE user_id=? GROUP BY category",
        (uid,),
    ).fetchall()

    recent_expenses = conn.execute(
        "SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC, id DESC LIMIT 5", (uid,)
    ).fetchall()

    conn.close()

    balance = total_income - total_expense
    savings_rate = round((balance / total_income) * 100, 1) if total_income > 0 else 0

    return render_template(
        "dashboard.html",
        total_expense=total_expense,
        total_income=total_income,
        balance=balance,
        savings_rate=savings_rate,
        category_labels=[r["category"] for r in category_rows],
        category_values=[r["total"] for r in category_rows],
        recent_expenses=recent_expenses,
    )


@app.route("/expenses/add", methods=["GET", "POST"])
@login_required
def add_expense():
    if request.method == "POST":
        amount = request.form.get("amount")
        category = request.form.get("category")
        description = request.form.get("description", "")
        payment_method = request.form.get("payment_method")
        date = request.form.get("date") or datetime.now().strftime("%Y-%m-%d")

        if not amount or not category:
            flash("Amount and category are required.", "error")
            return render_template("add_expense.html", categories=CATEGORIES)

        conn = get_db()
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, description, payment_method, date) VALUES (?,?,?,?,?,?)",
            (session["user_id"], float(amount), category, description, payment_method, date),
        )
        conn.commit()
        conn.close()
        flash("Expense added.", "success")
        return redirect(url_for("view_expenses"))

    return render_template("add_expense.html", categories=CATEGORIES, today=datetime.now().strftime("%Y-%m-%d"))


@app.route("/expenses")
@login_required
def view_expenses():
    conn = get_db()
    expenses = conn.execute(
        "SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC, id DESC", (session["user_id"],)
    ).fetchall()
    conn.close()
    return render_template("view_expenses.html", expenses=expenses)


@app.route("/expenses/delete/<int:expense_id>")
@login_required
def delete_expense(expense_id):
    conn = get_db()
    conn.execute("DELETE FROM expenses WHERE id=? AND user_id=?", (expense_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Expense removed.", "success")
    return redirect(url_for("view_expenses"))


@app.route("/expenses/search")
@login_required
def search_expenses():
    uid = session["user_id"]
    keyword = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    date_from = request.args.get("from", "")
    date_to = request.args.get("to", "")

    query = "SELECT * FROM expenses WHERE user_id=?"
    params = [uid]

    if keyword:
        query += " AND description LIKE ?"
        params.append(f"%{keyword}%")
    if category:
        query += " AND category=?"
        params.append(category)
    if date_from:
        query += " AND date>=?"
        params.append(date_from)
    if date_to:
        query += " AND date<=?"
        params.append(date_to)

    query += " ORDER BY date DESC"

    conn = get_db()
    results = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "search.html",
        results=results,
        categories=CATEGORIES,
        keyword=keyword,
        category=category,
        date_from=date_from,
        date_to=date_to,
    )


@app.route("/income", methods=["GET", "POST"])
@login_required
def income():
    if request.method == "POST":
        amount = request.form.get("amount")
        source = request.form.get("source")
        notes = request.form.get("notes", "")
        date = request.form.get("date") or datetime.now().strftime("%Y-%m-%d")

        conn = get_db()
        conn.execute(
            "INSERT INTO income (user_id, amount, source, notes, date) VALUES (?,?,?,?,?)",
            (session["user_id"], float(amount), source, notes, date),
        )
        conn.commit()
        conn.close()
        flash("Income added.", "success")
        return redirect(url_for("income"))

    conn = get_db()
    records = conn.execute(
        "SELECT * FROM income WHERE user_id=? ORDER BY date DESC", (session["user_id"],)
    ).fetchall()
    total = sum(r["amount"] for r in records)
    conn.close()
    return render_template("income.html", records=records, total=total, today=datetime.now().strftime("%Y-%m-%d"))


@app.route("/budget", methods=["GET", "POST"])
@login_required
def budget():
    uid = session["user_id"]
    conn = get_db()

    if request.method == "POST":
        category = request.form.get("category")
        limit_amount = request.form.get("limit")
        existing = conn.execute(
            "SELECT id FROM budgets WHERE user_id=? AND category=?", (uid, category)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE budgets SET monthly_limit=? WHERE id=?", (float(limit_amount), existing["id"])
            )
        else:
            conn.execute(
                "INSERT INTO budgets (user_id, category, monthly_limit) VALUES (?,?,?)",
                (uid, category, float(limit_amount)),
            )
        conn.commit()
        flash("Budget saved.", "success")

    budgets = conn.execute("SELECT * FROM budgets WHERE user_id=?", (uid,)).fetchall()

    budget_status = []
    for b in budgets:
        spent = conn.execute(
            "SELECT COALESCE(SUM(amount),0) AS total FROM expenses WHERE user_id=? AND category=?",
            (uid, b["category"]),
        ).fetchone()["total"]
        pct = round((spent / b["monthly_limit"]) * 100, 1) if b["monthly_limit"] > 0 else 0
        budget_status.append({
            "category": b["category"],
            "limit": b["monthly_limit"],
            "spent": spent,
            "pct": min(pct, 100),
            "over": spent > b["monthly_limit"],
        })

    conn.close()
    return render_template("budget.html", budget_status=budget_status, categories=CATEGORIES)


@app.route("/reports")
@login_required
def reports():
    uid = session["user_id"]
    period = request.args.get("period", "monthly")
    conn = get_db()

    if period == "yearly":
        date_filter = datetime.now().strftime("%Y")
        rows = conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses WHERE user_id=? AND date LIKE ? GROUP BY category",
            (uid, f"{date_filter}%"),
        ).fetchall()
    else:
        date_filter = datetime.now().strftime("%Y-%m")
        rows = conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses WHERE user_id=? AND date LIKE ? GROUP BY category",
            (uid, f"{date_filter}%"),
        ).fetchall()

    conn.close()
    grand_total = sum(r["total"] for r in rows) or 1
    breakdown = [
        {"category": r["category"], "total": r["total"], "pct": round((r["total"] / grand_total) * 100, 1)}
        for r in rows
    ]

    return render_template("reports.html", breakdown=breakdown, period=period, grand_total=grand_total)


@app.route("/reports/download/<fmt>")
@login_required
def download_report(fmt):
    uid = session["user_id"]
    period = request.args.get("period", "monthly")
    conn = get_db()

    date_filter = datetime.now().strftime("%Y") if period == "yearly" else datetime.now().strftime("%Y-%m")
    rows = conn.execute(
        "SELECT category, SUM(amount) AS total FROM expenses WHERE user_id=? AND date LIKE ? GROUP BY category",
        (uid, f"{date_filter}%"),
    ).fetchall()
    conn.close()

    if fmt == "excel":
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report"
        ws.append(["Category", "Amount Spent"])
        header_fill = PatternFill(start_color="6B21A8", end_color="6B21A8", fill_type="solid")
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = header_fill
        for r in rows:
            ws.append([r["category"], r["total"]])
        ws.column_dimensions["A"].width = 25
        ws.column_dimensions["B"].width = 15

        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="expense_report.xlsx",
                          mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    else:
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = [Paragraph("Smart Expense Tracker - Report", styles["Title"]), Spacer(1, 0.5 * cm)]

        data = [["Category", "Amount Spent"]] + [[r["category"], f"{r['total']:.2f}"] for r in rows]
        table = Table(data, colWidths=[8 * cm, 6 * cm])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6B21A8")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5EEFB")]),
        ]))
        elements.append(table)
        doc.build(elements)
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name="expense_report.pdf", mimetype="application/pdf")


if __name__ == "__main__":
    init_db()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)

