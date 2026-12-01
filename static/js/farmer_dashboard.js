
document.addEventListener("DOMContentLoaded", loadFarmerDashboard);


async function loadFarmerDashboard() {
    const container = document.getElementById("farmerProductsContainer");

    if (!container) return;

    container.textContent = "Loading your crop listings...";

    try {
        const response = await fetch("/api/products/my", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            container.textContent =
                result.message || "Unable to load listings.";
            return;
        }

        const products = result.data.products || [];

        // Update total products count
        const totalProductsCount =
            document.getElementById("totalProductsCount");

        if (totalProductsCount) {
            totalProductsCount.textContent = products.length;
        }

        // Load completed transactions count
        await loadCompletedTransactions();

        container.replaceChildren();

        if (products.length === 0) {
            container.textContent = "You haven't listed any crops yet.";

            const activeBidsCount =
                document.getElementById("activeBidsCount");

            if (activeBidsCount) {
                activeBidsCount.textContent = "0";
            }

            return;
        }

        let totalActiveBids = 0;

        for (const product of products) {
            const card = document.createElement("div");
            card.className = "card shadow-sm p-3 mb-4";

            const title = document.createElement("h4");
            title.className = "text-success";
            title.textContent = product.crop_name;

            const details = document.createElement("p");
            details.textContent =
                `Quantity: ${product.quantity} ${product.unit} | ` +
                `Expected price: ₹${product.expected_price} per ${product.unit} | ` +
                `Status: ${product.status}`;

            const bidsTitle = document.createElement("h5");
            bidsTitle.textContent = "Bids received";

            const bidsContainer = document.createElement("div");
            bidsContainer.textContent = "Loading bids...";

            card.append(title, details, bidsTitle, bidsContainer);
            container.appendChild(card);

            const activeCount = await loadProductBids(
                product.product_id,
                bidsContainer
            );

            totalActiveBids += activeCount;
        }

        // Update active bids count
        const activeBidsCount =
            document.getElementById("activeBidsCount");

        if (activeBidsCount) {
            activeBidsCount.textContent = totalActiveBids;
        }

    } catch (error) {
        console.error("Farmer dashboard error:", error);
        container.textContent =
            "Unable to load your listings. Please try again.";
    }
}


// Load completed transactions count
async function loadCompletedTransactions() {
    const countElement = document.getElementById(
        "completedTransactionsCount"
    );

    if (!countElement) return;

    // Default value
    countElement.textContent = "0";

    try {
        const response = await fetch("/api/transactions", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            console.error(
                "Transactions API error:",
                result.message
            );
            return;
        }

        const transactions = result.data.transactions || [];

        const completedCount = transactions.filter(transaction =>
            String(transaction.status).toLowerCase() === "completed"
        ).length;

        countElement.textContent = completedCount;

    } catch (error) {
        console.error("Transactions loading error:", error);
    }
}


// Load bids for an individual product
async function loadProductBids(productId, container) {
    try {
        const response = await fetch(
            `/api/products/${productId}/bids`,
            {
                credentials: "same-origin"
            }
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            container.textContent =
                result.message || "Unable to load bids.";
            return 0;
        }

        const bids = result.data.bids || [];

        container.replaceChildren();

        if (bids.length === 0) {
            container.textContent =
                "No bids received for this crop yet.";
            return 0;
        }

        let activeCount = 0;

        for (const bid of bids) {
            if (bid.status === "active") {
                activeCount++;
            }

            const bidCard = document.createElement("div");
            bidCard.className = "border rounded p-3 mb-3";

            const buyer = document.createElement("p");
            buyer.textContent = `Buyer: ${bid.buyer_name}`;

            const amount = document.createElement("p");
            amount.textContent =
                `Bid: ₹${bid.bid_amount} per unit`;

            const quantity = document.createElement("p");
            quantity.textContent =
                `Quantity: ${bid.quantity}`;

            const status = document.createElement("p");
            status.textContent = `Status: ${bid.status}`;

            bidCard.append(buyer, amount, quantity, status);

            // Show Accept Bid button only for active bids
            if (bid.status === "active") {
                const button = document.createElement("button");

                button.type = "button";
                button.className = "btn btn-success";
                button.textContent = "Accept Bid";

                button.addEventListener("click", () => {
                    acceptBid(bid.bid_id);
                });

                bidCard.appendChild(button);
            }

            container.appendChild(bidCard);
        }

        return activeCount;

    } catch (error) {
        console.error("Bids loading error:", error);
        container.textContent = "Unable to load bids.";
        return 0;
    }
}


// Accept a buyer's bid
async function acceptBid(bidId) {
    if (!confirm("Are you sure you want to accept this bid?")) {
        return;
    }

    try {
        const response = await fetch(
            `/api/bids/${bidId}/accept`,
            {
                method: "POST",
                credentials: "same-origin"
            }
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            alert(result.message || "Unable to accept bid.");
            return;
        }

        alert("Bid accepted successfully!");

        await loadFarmerDashboard();

    } catch (error) {
        console.error("Accept bid error:", error);
        alert("Something went wrong while accepting the bid.");
    }
}
document.addEventListener("DOMContentLoaded", loadFarmerEquipmentOrders);

async function loadFarmerEquipmentOrders() {
    const container = document.getElementById("farmerEquipmentOrders");

    if (!container) return;

    try {
        const response = await fetch("/api/equipment/orders/my", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!result.success) {
            container.textContent = result.message || "Unable to load orders.";
            return;
        }

        const orders = result.data.orders || [];

        if (orders.length === 0) {
            container.innerHTML = "<p>No equipment orders yet.</p>";
            return;
        }

        container.innerHTML = orders.map(order => `
            <div class="card shadow-sm mb-3 p-3">
                <h5>${order.equipment_name}</h5>
                <p>Order ID: ${order.equipment_order_id}</p>
                <p>Quantity: ${order.quantity}</p>
                <p>Unit Price: ₹${order.unit_price}</p>
                <p>Total Amount: ₹${order.total_amount}</p>
                <p>Status: <strong>${order.status}</strong></p>
            </div>
        `).join("");

    } catch (error) {
        console.error("Equipment orders error:", error);
        container.textContent = "Error loading equipment orders.";
    }
}