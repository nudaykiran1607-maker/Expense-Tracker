document.addEventListener("DOMContentLoaded", () => {
  const state = {
    transactions: (window.INITIAL_DASHBOARD && window.INITIAL_DASHBOARD.transactions) || [],
    filterType: "all",
    filterCategory: "all",
    searchQuery: "",
  };

  // Elements
  const sidebar = document.getElementById("sidebar");
  const sidebarOverlay = document.getElementById("sidebarOverlay");
  const openSidebarBtn = document.getElementById("openSidebarBtn");
  const closeSidebarBtn = document.getElementById("closeSidebarBtn");
  const navLinks = document.querySelectorAll(".nav-link");

  const quickIncomeBtn = document.getElementById("quickIncomeBtn");
  const quickExpenseBtn = document.getElementById("quickExpenseBtn");

  const transactionForm = document.getElementById("transactionForm");
  const typeIncomeRadio = document.getElementById("typeIncome");
  const typeExpenseRadio = document.getElementById("typeExpense");
  const titleInput = document.getElementById("titleInput");
  const amountInput = document.getElementById("amountInput");
  const categoryInput = document.getElementById("categoryInput");
  const dateInput = document.getElementById("dateInput");
  const formFeedback = document.getElementById("formFeedback");
  const submitBtn = document.getElementById("submitBtn");

  const totalIncomeValue = document.getElementById("totalIncomeValue");
  const totalExpensesValue = document.getElementById("totalExpensesValue");
  const remainingBalanceValue = document.getElementById("remainingBalanceValue");
  const incomeCountText = document.getElementById("incomeCountText");
  const expenseCountText = document.getElementById("expenseCountText");
  const balanceStatusBadge = document.getElementById("balanceStatusBadge");
  const breakdownTotalPill = document.getElementById("breakdownTotalPill");
  const breakdownList = document.getElementById("breakdownList");
  const transactionsBody = document.getElementById("transactionsBody");

  const filterTabs = document.querySelectorAll(".filter-tab");
  const filterCategory = document.getElementById("filterCategory");
  const searchInput = document.getElementById("searchInput");

  const healthDot = document.getElementById("healthDot");
  const healthLabel = document.getElementById("healthLabel");
  const toast = document.getElementById("toast");

  let toastTimer = null;

  function formatCurrency(value) {
    const num = Number(value) || 0;
    const absFormatted = Math.abs(num).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    return num < 0 ? `-$${absFormatted}` : `$${absFormatted}`;
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
  }

  function showToast(message, isError = false) {
    toast.textContent = message;
    toast.classList.toggle("error", isError);
    toast.classList.add("show");

    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 3000);
  }

  function setFormFeedback(message, type = "") {
    formFeedback.textContent = message;
    formFeedback.className = "form-feedback" + (type ? ` ${type}` : "");
  }

  // Mobile sidebar controls
  function openSidebar() {
    sidebar.classList.add("open");
    sidebarOverlay.classList.add("open");
  }

  function closeSidebar() {
    sidebar.classList.remove("open");
    sidebarOverlay.classList.remove("open");
  }

  openSidebarBtn?.addEventListener("click", openSidebar);
  closeSidebarBtn?.addEventListener("click", closeSidebar);
  sidebarOverlay?.addEventListener("click", closeSidebar);

  navLinks.forEach((link) => {
    link.addEventListener("click", () => {
      navLinks.forEach((item) => item.classList.remove("active"));
      link.classList.add("active");
      closeSidebar();
    });
  });

  // Quick action buttons
  function jumpToForm(type) {
    if (type === "income") {
      typeIncomeRadio.checked = true;
    } else {
      typeExpenseRadio.checked = true;
    }
    document.getElementById("add-transaction")?.scrollIntoView({ behavior: "smooth" });
    setTimeout(() => titleInput?.focus(), 250);
  }

  quickIncomeBtn?.addEventListener("click", () => jumpToForm("income"));
  quickExpenseBtn?.addEventListener("click", () => jumpToForm("expense"));

  // Render summary cards
  function renderSummary(summary) {
    totalIncomeValue.textContent = formatCurrency(summary.total_income);
    totalExpensesValue.textContent = formatCurrency(summary.total_expenses);
    remainingBalanceValue.textContent = formatCurrency(summary.remaining_balance);
    incomeCountText.textContent = summary.income_count;
    expenseCountText.textContent = summary.expense_count;
    breakdownTotalPill.textContent = `${formatCurrency(summary.total_expenses)} spent`;

    if (summary.remaining_balance >= 0) {
      balanceStatusBadge.textContent = "Positive cash flow";
      balanceStatusBadge.classList.remove("negative");
    } else {
      balanceStatusBadge.textContent = "Expenses exceed income";
      balanceStatusBadge.classList.add("negative");
    }
  }

  // Render category breakdown bars
  function renderBreakdown(breakdown) {
    breakdownList.innerHTML = breakdown
      .map((item) => {
        const slug = item.category.toLowerCase();
        return `
          <div class="breakdown-item">
            <div class="breakdown-row">
              <div class="breakdown-name">
                <span class="category-dot cat-${slug}"></span>
                <span>${escapeHtml(item.category)}</span>
              </div>
              <div class="breakdown-values">
                <span class="breakdown-amount">${formatCurrency(item.amount)}</span>
                <span class="breakdown-percent">${item.percentage}%</span>
              </div>
            </div>
            <div class="progress-track">
              <div class="progress-fill cat-${slug}" style="width: ${item.percentage}%"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  // Render filtered transactions table
  function renderTransactions() {
    const query = state.searchQuery.trim().toLowerCase();
    const filtered = state.transactions.filter((tx) => {
      const matchesType =
        state.filterType === "all" || tx.transaction_type === state.filterType;
      const matchesCategory =
        state.filterCategory === "all" || tx.category === state.filterCategory;
      const matchesQuery =
        !query ||
        tx.title.toLowerCase().includes(query) ||
        tx.category.toLowerCase().includes(query);
      return matchesType && matchesCategory && matchesQuery;
    });

    if (filtered.length === 0) {
      transactionsBody.innerHTML = `
        <tr class="empty-row">
          <td colspan="6">
            <div class="empty-state">
              <p class="empty-title">No matching transactions</p>
              <p class="empty-subtitle">Add a transaction or adjust your filters to see results.</p>
            </div>
          </td>
        </tr>
      `;
      return;
    }

    transactionsBody.innerHTML = filtered
      .map((tx) => {
        const isIncome = tx.transaction_type === "income";
        const sign = isIncome ? "+" : "-";
        const amountClass = isIncome ? "amount-income" : "amount-expense";
        const typeLabel = isIncome ? "Income" : "Expense";

        return `
          <tr data-id="${tx.id}">
            <td class="cell-date">${escapeHtml(tx.transaction_date)}</td>
            <td class="cell-title">${escapeHtml(tx.title)}</td>
            <td><span class="category-badge">${escapeHtml(tx.category)}</span></td>
            <td><span class="type-badge type-${tx.transaction_type}">${typeLabel}</span></td>
            <td class="text-right cell-amount ${amountClass}">${sign}${formatCurrency(tx.amount)}</td>
            <td class="text-right">
              <button
                type="button"
                class="btn-delete"
                data-delete-id="${tx.id}"
                aria-label="Delete ${escapeHtml(tx.title)}"
              >
                Delete
              </button>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  function applyDashboardUpdate(data) {
    state.transactions = data.transactions || [];
    renderSummary(data.summary);
    renderBreakdown(data.category_breakdown);
    renderTransactions();
  }

  // Handle Add Transaction Form Submit
  transactionForm?.addEventListener("submit", async (event) => {
    event.preventDefault();
    setFormFeedback("");

    const payload = {
      title: titleInput.value.trim(),
      amount: amountInput.value,
      transaction_type: typeIncomeRadio.checked ? "income" : "expense",
      category: categoryInput.value,
      transaction_date: dateInput.value,
    };

    if (!payload.title) {
      setFormFeedback("Please enter a transaction description.", "error");
      titleInput.focus();
      return;
    }

    if (!payload.amount || Number(payload.amount) <= 0) {
      setFormFeedback("Please enter an amount greater than 0.", "error");
      amountInput.focus();
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "Saving...";

    try {
      const response = await fetch("/api/transactions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json();
      if (!response.ok) {
        setFormFeedback(data.error || "Could not save transaction.", "error");
        showToast(data.error || "Could not save transaction.", true);
        return;
      }

      applyDashboardUpdate(data);
      titleInput.value = "";
      amountInput.value = "";
      setFormFeedback("Transaction saved!", "success");
      showToast("Transaction added successfully.");
    } catch (error) {
      setFormFeedback("Network error while saving transaction.", "error");
      showToast("Network error while saving transaction.", true);
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Save Transaction";
    }
  });

  // Handle Delete Transaction (event delegation)
  transactionsBody?.addEventListener("click", async (event) => {
    const deleteBtn = event.target.closest("[data-delete-id]");
    if (!deleteBtn) return;

    const txId = deleteBtn.getAttribute("data-delete-id");
    deleteBtn.disabled = true;
    deleteBtn.textContent = "Deleting...";

    try {
      const response = await fetch(`/api/transactions/${txId}`, {
        method: "DELETE",
      });
      const data = await response.json();

      if (!response.ok) {
        showToast(data.error || "Could not delete transaction.", true);
        deleteBtn.disabled = false;
        deleteBtn.textContent = "Delete";
        return;
      }

      applyDashboardUpdate(data);
      showToast("Transaction deleted.");
    } catch (error) {
      showToast("Network error while deleting transaction.", true);
      deleteBtn.disabled = false;
      deleteBtn.textContent = "Delete";
    }
  });

  // Filter & Search Listeners
  filterTabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      filterTabs.forEach((item) => item.classList.remove("active"));
      tab.classList.add("active");
      state.filterType = tab.getAttribute("data-type") || "all";
      renderTransactions();
    });
  });

  filterCategory?.addEventListener("change", () => {
    state.filterCategory = filterCategory.value;
    renderTransactions();
  });

  searchInput?.addEventListener("input", () => {
    state.searchQuery = searchInput.value;
    renderTransactions();
  });

  // Check /health endpoint on load
  fetch("/health")
    .then((res) => {
      if (!res.ok) throw new Error("Unhealthy");
      return res.json();
    })
    .then((data) => {
      if (data.status === "healthy") {
        healthDot?.classList.remove("unhealthy");
        if (healthLabel) healthLabel.textContent = "System Healthy";
      }
    })
    .catch(() => {
      healthDot?.classList.add("unhealthy");
      if (healthLabel) healthLabel.textContent = "Health Check Failed";
    });
});
