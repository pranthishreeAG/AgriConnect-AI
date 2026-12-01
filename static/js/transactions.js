
document.addEventListener("DOMContentLoaded", loadTransactions);

async function loadTransactions() {
    const container = document.getElementById("transactionsContainer");

    if (!container) return;

    container.textContent = "Loading transactions...";

    try {
        const response = await fetch("/api/transactions", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            container.textContent =
                result.message || "Unable to load transactions.";
            return;
        }

        const transactions = result.data.transactions || [];

        container.replaceChildren();

        if (transactions.length === 0) {
            container.textContent = "No transactions found yet.";
            return;
        }

        transactions.forEach(transaction => {
            const card = document.createElement("div");
            card.className = "card shadow-sm p-3 mb-3";

            const title = document.createElement("h5");
            title.className = "text-success";
            title.textContent =
                transaction.crop_name || "Crop transaction";

            const details = document.createElement("p");
            details.textContent =
                `Transaction ID: ${transaction.transaction_id}
                 | Quantity: ${transaction.quantity}
                 | Price per unit: ₹${transaction.price_per_unit}
                 | Total: ₹${transaction.total_amount}`;

            const status = document.createElement("p");
            status.textContent =
                `Transaction Status: ${transaction.status}`;

            const payment = document.createElement("p");
            payment.textContent =
                `Payment Status: ${transaction.payment_status}`;

            card.append(title, details, status, payment);

            // Show Pay Now only for pending payments
            if (
                transaction.payment_status &&
                transaction.payment_status.toLowerCase() === "pending"
            ) {
                const payButton = document.createElement("button");

                payButton.type = "button";
                payButton.className = "btn btn-success mt-2";
                payButton.textContent = "Pay Now";

                payButton.addEventListener("click", async function () {
                    const confirmed = confirm(
                        `Pay ₹${transaction.total_amount} from your demo wallet?`
                    );

                    if (!confirmed) return;

                    payButton.disabled = true;
                    payButton.textContent = "Processing...";

                    try {
                        const payResponse = await fetch("/api/wallet/pay", {
                            method: "POST",
                            credentials: "same-origin",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                transaction_id: transaction.transaction_id
                            })
                        });

                        const payResult = await payResponse.json();

                        if (!payResponse.ok || !payResult.success) {
                            throw new Error(
                                payResult.message || "Payment failed."
                            );
                        }

                        alert("Payment successful!");

                        await loadTransactions();

                    } catch (error) {
                        alert(error.message);

                        payButton.disabled = false;
                        payButton.textContent = "Pay Now";
                    }
                });

                card.appendChild(payButton);
            }

            container.appendChild(card);
        });

    } catch (error) {
        console.error("Transaction loading error:", error);
        container.textContent = "Something went wrong.";
    }
}

