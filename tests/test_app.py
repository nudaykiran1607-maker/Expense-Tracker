"""Automated Pytest suite for Personal Expense Tracker."""

from pathlib import Path
import sys

import pytest

# Ensure project root is importable when running `pytest` directly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import CATEGORIES, create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    """Create a Flask test client backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_expenses.db"
    app = create_app({"TESTING": True, "DATABASE": str(db_file)})
    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    """GET /health should report healthy application and database status."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data == {"status": "healthy", "database": "connected"}


def test_dashboard_renders_categories_and_initial_totals(client):
    """GET / should render the dashboard with all expected categories and zero totals."""
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)

    assert "Personal Expense Tracker" in html
    assert "Total Income" in html
    assert "Total Expenses" in html
    assert "Remaining Balance" in html

    for category in CATEGORIES:
        assert category in html


def test_add_income_and_expense_updates_summary_and_breakdown(client):
    """Adding income and expenses should calculate totals, balance, and category breakdown."""
    income_res = client.post(
        "/api/transactions",
        json={
            "title": "Monthly Salary",
            "amount": 3000,
            "transaction_type": "income",
            "category": "Other",
            "transaction_date": "2026-12-01",
        },
    )
    assert income_res.status_code == 201
    income_data = income_res.get_json()
    assert income_data["summary"]["total_income"] == 3000.0
    assert income_data["summary"]["total_expenses"] == 0.0
    assert income_data["summary"]["remaining_balance"] == 3000.0

    expense_1 = client.post(
        "/api/transactions",
        json={
            "title": "Grocery Market",
            "amount": 150,
            "transaction_type": "expense",
            "category": "Food",
            "transaction_date": "2026-12-02",
        },
    )
    assert expense_1.status_code == 201

    expense_2 = client.post(
        "/api/transactions",
        json={
            "title": "Train Ticket",
            "amount": 50,
            "transaction_type": "expense",
            "category": "Travel",
            "transaction_date": "2026-12-03",
        },
    )
    assert expense_2.status_code == 201

    latest = expense_2.get_json()
    assert latest["summary"]["total_income"] == 3000.0
    assert latest["summary"]["total_expenses"] == 200.0
    assert latest["summary"]["remaining_balance"] == 2800.0
    assert latest["summary"]["income_count"] == 1
    assert latest["summary"]["expense_count"] == 2

    breakdown = {item["category"]: item for item in latest["category_breakdown"]}
    assert breakdown["Food"]["amount"] == 150.0
    assert breakdown["Food"]["percentage"] == 75.0
    assert breakdown["Travel"]["amount"] == 50.0
    assert breakdown["Travel"]["percentage"] == 25.0
    assert breakdown["Bills"]["amount"] == 0.0


def test_filter_transactions_by_type_and_category(client):
    """GET /api/transactions should support filtering by type and category."""
    client.post(
        "/api/transactions",
        json={
            "title": "Freelance Project",
            "amount": 800,
            "transaction_type": "income",
            "category": "Other",
            "transaction_date": "2026-12-05",
        },
    )
    client.post(
        "/api/transactions",
        json={
            "title": "Internet Bill",
            "amount": 60,
            "transaction_type": "expense",
            "category": "Bills",
            "transaction_date": "2026-12-06",
        },
    )
    client.post(
        "/api/transactions",
        json={
            "title": "Online Course",
            "amount": 120,
            "transaction_type": "expense",
            "category": "Education",
            "transaction_date": "2026-12-07",
        },
    )

    res_expense = client.get("/api/transactions?type=expense")
    assert res_expense.status_code == 200
    assert len(res_expense.get_json()["transactions"]) == 2

    res_bills = client.get("/api/transactions?category=Bills")
    assert res_bills.status_code == 200
    bills_txs = res_bills.get_json()["transactions"]
    assert len(bills_txs) == 1
    assert bills_txs[0]["title"] == "Internet Bill"


@pytest.mark.parametrize(
    "payload",
    [
        {"title": "", "amount": 10, "transaction_type": "expense", "category": "Food"},
        {"title": "Coffee", "amount": 0, "transaction_type": "expense", "category": "Food"},
        {"title": "Coffee", "amount": -5, "transaction_type": "expense", "category": "Food"},
        {"title": "Coffee", "amount": "NaN", "transaction_type": "expense", "category": "Food"},
        {"title": "Coffee", "amount": 5, "transaction_type": "transfer", "category": "Food"},
        {"title": "Coffee", "amount": 5, "transaction_type": "expense", "category": "InvalidCat"},
        {
            "title": "Coffee",
            "amount": 5,
            "transaction_type": "expense",
            "category": "Food",
            "transaction_date": "not-a-date",
        },
    ],
)
def test_validation_rejects_invalid_transactions(client, payload):
    """Invalid payloads should return 400 with an informative error message."""
    response = client.post("/api/transactions", json=payload)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_delete_transaction_updates_totals_and_handles_missing_id(client):
    """DELETE /api/transactions/<id> should remove the row and recalculate totals."""
    create_res = client.post(
        "/api/transactions",
        json={
            "title": "Sneakers",
            "amount": 95.5,
            "transaction_type": "expense",
            "category": "Shopping",
            "transaction_date": "2026-12-08",
        },
    )
    tx_id = create_res.get_json()["transaction"]["id"]

    delete_res = client.delete(f"/api/transactions/{tx_id}")
    assert delete_res.status_code == 200
    delete_data = delete_res.get_json()
    assert delete_data["summary"]["total_expenses"] == 0.0
    assert delete_data["transactions"] == []

    missing_res = client.delete(f"/api/transactions/{tx_id}")
    assert missing_res.status_code == 404


def test_html_form_add_and_delete_fallback(client):
    """Standard form POST routes should add and delete transactions cleanly."""
    add_res = client.post(
        "/transactions",
        data={
            "title": "Book Purchase",
            "amount": "24.99",
            "transaction_type": "expense",
            "category": "Education",
            "transaction_date": "2026-12-10",
        },
        follow_redirects=True,
    )
    assert add_res.status_code == 200
    assert "Book Purchase" in add_res.get_data(as_text=True)

    list_res = client.get("/api/transactions")
    tx_id = list_res.get_json()["transactions"][0]["id"]

    del_res = client.post(f"/transactions/{tx_id}/delete", follow_redirects=True)
    assert del_res.status_code == 200
    assert "Book Purchase" not in del_res.get_data(as_text=True)
