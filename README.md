# Personal Expense Tracker

A clean, beginner-friendly **Personal Expense Tracker** web application built with **Python Flask**, **SQLite**, **HTML/CSS/JavaScript**, and **Pytest**.

## Features

- **Modern Dashboard**: Responsive green, white, and dark navy interface with sidebar navigation.
- **Income & Expense Tracking**: Add both income and expense transactions with description, amount, category, and date.
- **Categories**: Categorize entries under `Food`, `Travel`, `Shopping`, `Education`, `Bills`, or `Other`.
- **Financial Summary Cards**: Live totals for **Total Income**, **Total Expenses**, and **Remaining Balance**.
- **Expense Breakdown**: Visual category-by-category spending breakdown with amounts and percentages.
- **Transaction History**: Filter by type (`All`, `Income`, `Expense`), filter by category, search descriptions, and delete transactions.
- **Health Monitoring**: Built-in `/health` endpoint verifying application and SQLite database status.

## Project Structure

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions automated testing workflow
├── static/
│   ├── css/
│   │   └── style.css       # Green, white, and dark navy dashboard styling
│   └── js/
│       └── app.js          # Client-side API requests, filters, and DOM updates
├── templates/
│   └── index.html          # Main dashboard Jinja2 template
├── tests/
│   └── test_app.py         # Pytest automated test suite
├── app.py                  # Flask application, API routes, and SQLite helpers
├── requirements.txt        # Python dependencies
├── Dockerfile              # Container image definition
├── .dockerignore           # Files excluded from Docker build context
├── .gitignore              # Files excluded from Git
└── README.md               # Project documentation
```

## Step-by-Step Setup & Run Locally

### 1. Clone or open the project folder

```bash
cd "Expense Tracker"
```

### 2. Create and activate a virtual environment (recommended)

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
python app.py
```

Open your browser and visit:
- Dashboard: `http://127.0.0.1:5000`
- Health check: `http://127.0.0.1:5000/health`

The SQLite database file is created automatically at `instance/expenses.db` on first run.

## Running Automated Tests

Run the Pytest suite from the project root:

```bash
pytest -v
```

## Running with Docker (Optional)

Build and run the container locally:

```bash
docker build -t personal-expense-tracker .
docker run -p 5000:5000 personal-expense-tracker
```

Then visit `http://127.0.0.1:5000`.
