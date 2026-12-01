
document.addEventListener("DOMContentLoaded", function () {

    const walletBalance = document.getElementById("walletBalance");
    const depositForm = document.getElementById("depositForm");
    const historyTable = document.getElementById("historyTable");

    // Run only on the wallet page
    if (!walletBalance || !depositForm || !historyTable) return;

    const depositMessage = document.getElementById("depositMessage");

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    function formatAmount(value) {
        const amount = Number(value);
        return Number.isFinite(amount) ? amount.toFixed(2) : "0.00";
    }

    // Load wallet balance
    async function loadWallet() {
        try {
            const response = await fetch("/api/wallet", {
                credentials: "same-origin"
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to load wallet.");
            }

            walletBalance.textContent =
                "₹ " + formatAmount(result.data.balance);

        } catch (error) {
            walletBalance.textContent = "Unavailable";
            depositMessage.textContent = error.message;
        }
    }

    // Load wallet transaction history
    async function loadHistory() {
        try {
            const response = await fetch("/api/wallet/history", {
                credentials: "same-origin"
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Unable to load transaction history."
                );
            }

            // Backend returns transactions inside result.data.transactions
            const history = result.data?.transactions || [];

            if (!Array.isArray(history) || history.length === 0) {
                historyTable.innerHTML = `
                    <tr>
                        <td colspan="5">No transactions found.</td>
                    </tr>
                `;
                return;
            }

            historyTable.innerHTML = history.map(item => `
                <tr>
                    <td>${escapeHTML(item.wallet_transaction_id)}</td>
                    <td>${escapeHTML(item.transaction_type)}</td>
                    <td>₹ ${formatAmount(item.amount)}</td>
                    <td>${escapeHTML(item.status)}</td>
                    <td>${escapeHTML(item.created_at)}</td>
                </tr>
            `).join("");

        } catch (error) {
            console.error("Wallet history error:", error);

            historyTable.innerHTML = `
                <tr>
                    <td colspan="5">${escapeHTML(error.message)}</td>
                </tr>
            `;
        }
    }

    // Add demo funds
    depositForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const amount = Number(
            document.getElementById("depositAmount").value
        );

        if (!Number.isFinite(amount) || amount <= 0) {
            depositMessage.textContent = "Enter a valid amount.";
            return;
        }

        const submitButton = depositForm.querySelector(
            'button[type="submit"]'
        );

        if (submitButton) submitButton.disabled = true;

        depositMessage.textContent = "Adding demo funds...";

        try {
            const response = await fetch("/api/wallet/deposit", {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    amount: amount
                })
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Deposit failed.");
            }

            depositMessage.textContent =
                "Demo funds added successfully!";

            depositForm.reset();

            await loadWallet();
            await loadHistory();

        } catch (error) {
            depositMessage.textContent = error.message;

        } finally {
            if (submitButton) submitButton.disabled = false;
        }
    });

    // Initial loading
    loadWallet();
    loadHistory();

});
