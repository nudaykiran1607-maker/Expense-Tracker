"""Personal Expense Tracker - Flask Backend with SQLite."""

from datetime import date
import math
import os
import sqlite3
from flask import Flask, g, jsonify, redirect, render_template, request, url_for

CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Bills", "Other"]
VALID_TYPES = {"income", "expense"}


def get_db_connection(database_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with row dictionary access enabled."""
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> sqlite3.Connection:
    """Get or open the SQLite connection for the current request."""
    if "db" not in g:
        g.db = get_db_connection(current_database_path())
    return g.db


def current_database_path() -> str:
    """Return the configured SQLite database file path."""
    from flask import current_app

    return current_app.config["DATABASE"]


def init_db(database_path: str) -> None:
    """Create the transactions table if it does not exist yet."""
    db_dir = os.path.dirname(database_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = get_db_connection(database_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount > 0),
                transaction_type TEXT NOT NULL CHECK (transaction_type IN ('income', 'expense')),
                category TEXT NOT NULL,
                transaction_date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def fetch_dashboard_data(
    conn: sqlite3.Connection,
    filter_type: str | None = None,
    filter_category: str | None = None,
) -> dict:
    """Query transactions, financial summary totals, and expense breakdown."""
    # Always compute overall totals across all stored transactions
    totals_row = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expenses,
            COUNT(CASE WHEN transaction_type = 'income' THEN 1 END) AS income_count,
            COUNT(CASE WHEN transaction_type = 'expense' THEN 1 END) AS expense_count
        FROM transactions
        """
    ).fetchone()

    total_income = round(float(totals_row["total_income"]), 2)
    total_expenses = round(float(totals_row["total_expenses"]), 2)
    remaining_balance = round(total_income - total_expenses, 2)

    # Expense breakdown across all 6 standard categories
    breakdown_rows = conn.execute(
        """
        SELECT category, COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE transaction_type = 'expense'
        GROUP BY category
        """
    ).fetchall()
    totals_by_category = {row["category"]: float(row["total"]) for row in breakdown_rows}

    category_breakdown = []
    for category in CATEGORIES:
        spent = round(totals_by_category.get(category, 0.0), 2)
        percentage = round((spent / total_expenses) * 100, 1) if total_expenses > 0 else 0.0
        category_breakdown.append(
            {
                "category": category,
                "amount": spent,
                "percentage": percentage,
            }
        )

    # Query filtered transaction list ordered newest first
    query = """
        SELECT id, title, amount, transaction_type, category, transaction_date, created_at
        FROM transactions
        WHERE 1=1
    """
    params: list[str] = []

    if filter_type in VALID_TYPES:
        query += " AND transaction_type = ?"
        params.append(filter_type)

    if filter_category in CATEGORIES:
        query += " AND category = ?"
        params.append(filter_category)

    query += " ORDER BY transaction_date DESC, id DESC"
    rows = conn.execute(query, params).fetchall()

    transactions = [
        {
            "id": row["id"],
            "title": row["title"],
            "amount": round(float(row["amount"]), 2),
            "transaction_type": row["transaction_type"],
            "category": row["category"],
            "transaction_date": row["transaction_date"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]

    return {
        "summary": {
            "total_income": total_income,
            "total_expenses": total_expenses,
            "remaining_balance": remaining_balance,
            "income_count": int(totals_row["income_count"]),
            "expense_count": int(totals_row["expense_count"]),
        },
        "category_breakdown": category_breakdown,
        "transactions": transactions,
    }


def validate_transaction_payload(data: dict) -> tuple[dict | None, str | None]:
    """Validate and normalize incoming transaction data."""
    title = str(data.get("title", "")).strip()
    if not title:
        return None, "Please enter a transaction description."
    if len(title) > 120:
        return None, "Description must be 120 characters or fewer."

    transaction_type = str(data.get("transaction_type", "")).strip().lower()
    if transaction_type not in VALID_TYPES:
        return None, "Transaction type must be 'income' or 'expense'."

    category = str(data.get("category", "")).strip()
    if category not in CATEGORIES:
        return None, f"Category must be one of: {', '.join(CATEGORIES)}."

    try:
        amount = float(data.get("amount", ""))
    except (TypeError, ValueError):
        return None, "Please enter a valid positive amount."

    if not math.isfinite(amount) or amount <= 0:
        return None, "Amount must be greater than zero."

    tx_date = str(data.get("transaction_date", "")).strip() or date.today().isoformat()
    try:
        date.fromisoformat(tx_date)
    except ValueError:
        return None, "Please provide a valid date in YYYY-MM-DD format."

    return {
        "title": title,
        "amount": round(amount, 2),
        "transaction_type": transaction_type,
        "category": category,
        "transaction_date": tx_date,
    }, None


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)

    default_db_path = os.path.join(app.root_path, "instance", "expenses.db")
    app.config.from_mapping(
        DATABASE=os.environ.get("DATABASE_PATH", default_db_path),
        TESTING=False,
    )

    if test_config is not None:
        app.config.update(test_config)

    init_db(app.config["DATABASE"])

    @app.teardown_appcontext
    def close_db(_error: BaseException | None) -> None:
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.route("/", methods=["GET"])
    def index():
        """Render the main Personal Expense Tracker dashboard."""
        db = get_db()
        dashboard = fetch_dashboard_data(db)
        return render_template(
            "index.html",
            categories=CATEGORIES,
            today=date.today().isoformat(),
            **dashboard,
        )

    @app.route("/health", methods=["GET"])
    def health():
        """Application monitoring endpoint checking server and database connectivity."""
        try:
            db = get_db()
            db.execute("SELECT 1").fetchone()
            return jsonify({"status": "healthy", "database": "connected"}), 200
        except sqlite3.Error as exc:
            return jsonify({"status": "unhealthy", "error": str(exc)}), 500

    @app.route("/api/transactions", methods=["GET"])
    def list_transactions():
        """Return transactions, totals, and category breakdown as JSON."""
        filter_type = request.args.get("type")
        filter_category = request.args.get("category")
        db = get_db()
        dashboard = fetch_dashboard_data(
            db, filter_type=filter_type, filter_category=filter_category
        )
        return jsonify(dashboard), 200

    @app.route("/api/transactions", methods=["POST"])
    def add_transaction_api():
        """Create a new income or expense transaction via JSON or form POST."""
        payload = request.get_json(silent=True) or request.form.to_dict()
        cleaned, error = validate_transaction_payload(payload)
        if error:
            return jsonify({"error": error}), 400

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO transactions (title, amount, transaction_type, category, transaction_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["amount"],
                cleaned["transaction_type"],
                cleaned["category"],
                cleaned["transaction_date"],
            ),
        )
        db.commit()

        created_row = db.execute(
            "SELECT id, title, amount, transaction_type, category, transaction_date, created_at FROM transactions WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

        return (
            jsonify(
                {
                    "message": "Transaction added successfully.",
                    "transaction": dict(created_row),
                    **fetch_dashboard_data(db),
                }
            ),
            201,
        )

    @app.route("/transactions", methods=["POST"])
    def add_transaction_form():
        """Fallback HTML form submission route for non-JS requests."""
        cleaned, error = validate_transaction_payload(request.form.to_dict())
        if error:
            return redirect(url_for("index"))

        db = get_db()
        db.execute(
            """
            INSERT INTO transactions (title, amount, transaction_type, category, transaction_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["amount"],
                cleaned["transaction_type"],
                cleaned["category"],
                cleaned["transaction_date"],
            ),
        )
        db.commit()
        return redirect(url_for("index"))

    @app.route("/api/transactions/<int:tx_id>", methods=["DELETE"])
    def delete_transaction_api(tx_id: int):
        """Delete a transaction by ID and return updated totals."""
        db = get_db()
        cursor = db.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        db.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Transaction not found."}), 404

        return (
            jsonify(
                {
                    "message": "Transaction deleted successfully.",
                    **fetch_dashboard_data(db),
                }
            ),
            200,
        )

    @app.route("/transactions/<int:tx_id>/delete", methods=["POST"])
    def delete_transaction_form(tx_id: int):
        """Fallback HTML form route for deleting a transaction."""
        db = get_db()
        db.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        db.commit()
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
