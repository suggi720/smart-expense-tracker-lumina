# 📊 Executive Technical Report: Lumina Smart Expense Tracker
> **Project Repository**: [suggi720/smart-expense-tracker-lumina](https://github.com/suggi720/smart-expense-tracker-lumina)  
> **System Architecture Version**: `v2.0.0-Lumina`  
> **Status**: Production Deployment Ready  

---

## 📌 Executive Summary

The **Lumina Smart Expense Tracker** is an enterprise-ready, personal finance web application designed to empower individuals with real-time financial control, intuitive budgeting, automated analytics, and dynamic PDF/Excel report exports. Built upon Python Flask, SQLite, and the **Lumina Glassmorphic Design System**, the application offers a seamlessly responsive, high-performance financial tracking solution.

---

## 🏗️ System Architecture & Data Schema

### High-Level Component Diagram

```mermaid
graph TD
    Client[Browser / Mobile Client] -->|HTTPS Requests| FlaskWSGI[Flask / Gunicorn WSGI Server]
    FlaskWSGI -->|Session Auth & Middleware| Controllers[Route Handlers]
    Controllers -->|SQL Query Engine| SQLite[(SQLite Database)]
    Controllers -->|Data Processing| ReportGen[ReportLab & OpenPyXL Engine]
    ReportGen -->|Binary Stream| Downloads[PDF / XLSX Exports]
```

### Relational Database Schema

```mermaid
erDiagram
    USERS ||--o{ EXPENSES : "logs"
    USERS ||--o{ INCOME : "earns"
    USERS ||--o{ BUDGETS : "defines"

    USERS {
        INTEGER id PK
        TEXT name
        TEXT email UNIQUE
        TEXT password
        TEXT created_at
    }

    EXPENSES {
        INTEGER id PK
        INTEGER user_id FK
        REAL amount
        TEXT category
        TEXT description
        TEXT payment_method
        TEXT date
    }

    INCOME {
        INTEGER id PK
        INTEGER user_id FK
        REAL amount
        TEXT source
        TEXT notes
        TEXT date
    }

    BUDGETS {
        INTEGER id PK
        INTEGER user_id FK
        TEXT category
        REAL monthly_limit
    }
```

---

## 🌟 Feature Matrix & Capabilities Report

| Feature Module | Technical Specification | Business & User Value |
| :--- | :--- | :--- |
| **Authentication Engine** | PBKDF2:SHA256 password hashing with Flask Session tracking | Ensures data privacy and isolation for multi-user accounts |
| **Financial Dashboard** | Dynamic Chart.js Doughnut chart + KPI metrics (Balance, Income, Outflow, Savings Rate) | Immediate real-time insight into personal net surplus & savings targets |
| **Expense Management** | Categorized expense logger supporting UPI, Cards, Net Banking & Cash | Full visibility into spending breakdown across 6 core spending categories |
| **Income Tracking** | Source-mapped revenue recorder with historical transaction table | Comprehensive cash flow tracking and net savings calculations |
| **Budget Enforcement** | Category-based monthly spending limits with animated progress bars & threshold alerts | Prevents overspending by alerting users when category limits are exceeded |
| **Search & Filtering** | Multi-parameter SQL search (Keyword, Category, Date range) | Quick retrieval of historical receipts and specific transactions |
| **Report Generation** | In-memory binary generation via ReportLab (PDF) & OpenPyXL (Excel) | Downloadable, professional reports ready for tax or audit purposes |

---

## 🎨 Lumina Design System Architecture

The Lumina Design System adheres to modern aesthetic standards:

- **Theme Palette**: Deep Space Navy (`#090D16`) with Lumina Indigo (`#6366F1`), Emerald (`#10B981`), Amber Gold (`#F59E0B`), and Rose (`#F43F5E`) glow accents.
- **Glassmorphic Surface**: Layered card components utilizing `backdrop-filter: blur(16px)`, `rgba(22, 28, 45, 0.65)` backgrounds, and translucent gradient borders.
- **Typography Standard**: Google Font **Outfit** for structural headers and numerical metrics; **Inter** for clean UI navigation and input fields.
- **Micro-Interactions**: Smooth 250ms `cubic-bezier(0.4, 0, 0.2, 1)` transitions, floating card elevations on hover, and active state glowing pills.

---

## 🚀 Deployment Guide & Production Configuration

The project is structured in a **Zero-Configuration Deployment Format** supported by major cloud platforms:

### 1. Vercel Deployment (Serverless WSGI)
The project includes `vercel.json` and `wsgi.py` for seamless Vercel deployment:
- Entry point: `wsgi.py`
- Routing: Handled by `@vercel/python` builder

```bash
# Deploy via Vercel CLI
vercel --prod
```

### 2. Render / Heroku / Railway Deployment
Configured via `Procfile` utilizing `gunicorn`:
- Web command: `web: gunicorn app:app`
- Runtime: Python 3.11 (`runtime.txt`)

### 3. Local Development Setup

```bash
# 1. Clone repository
git clone https://github.com/suggi720/smart-expense-tracker-lumina.git
cd smart-expense-tracker-lumina

# 2. Install dependencies
pip install -r requirements.txt

# 3. Environment variable setup (Optional)
cp .env.example .env

# 4. Start local development server
python app.py
```
> Navigate to `http://127.0.0.1:5000` in your web browser.

---

## 🔒 Security & Quality Assurance Report

1. **SQL Injection Mitigation**: All database queries utilize parameterized SQL execution (`cur.execute("SELECT ... WHERE user_id=?", (uid,))`).
2. **Session Security**: Session tokens are signed using environment-configurable `SECRET_KEY` secrets.
3. **Password Security**: Zero plain-text storage; passwords hashed via standard Werkzeug PBKDF2 routines.
4. **Clean Code Hygiene**: Strict `.gitignore` rules prevent database files (`database.db`), credentials (`.env`), and temporary binaries from leaking into version control.

---

## 📁 Repository Directory Structure

```
smart-expense-tracker-lumina/
├── app.py              # Main Flask application, routes & business logic
├── wsgi.py             # Serverless / WSGI application entrypoint
├── database.db         # SQLite database (Auto-initialized on boot)
├── requirements.txt    # Production Python dependencies
├── Procfile            # Deployment script for Render / Heroku / Railway
├── vercel.json         # Vercel serverless deployment specification
├── runtime.txt         # Environment Python version declaration
├── .env.example        # Production environment configuration template
├── .gitignore          # Version control exclusion rules
├── static/
│   └── style.css       # Lumina Glassmorphism Design System CSS
└── templates/
    ├── base.html       # Base layout with sidebar navigation & toasts
    ├── dashboard.html  # Analytics dashboard with Chart.js
    ├── add_expense.html# Transaction entry form
    ├── view_expenses.html# Detailed expense management table
    ├── income.html     # Income tracker and log
    ├── budget.html     # Monthly budget limit configuration
    ├── search.html     # Advanced expense search & filtering
    ├── reports.html    # Monthly / Yearly analytics and export portal
    ├── login.html      # Authentication sign-in view
    └── register.html   # User registration view
```

---

## 📄 License & Attribution

Distributed under the **MIT License**. Built with ❤️ for financial clarity and modern visual excellence.
