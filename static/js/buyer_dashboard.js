
document.addEventListener("DOMContentLoaded", async function () {

    const container = document.getElementById("myBidsContainer");
    const totalBids = document.getElementById("totalBids");

    try {
        const response = await fetch("/api/bids/my");
        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to load bids");
        }

        const bids = result.data.bids || [];

        totalBids.textContent = bids.length;

        if (bids.length === 0) {
            container.innerHTML = "<p>You haven't placed any bids yet.</p>";
            return;
        }

        container.innerHTML = bids.map(bid => `
            <div class="stat-card">
                <h3>${bid.crop_name}</h3>
                <p>Bid Amount: ₹${bid.bid_amount}</p>
                <p>Quantity: ${bid.quantity} kg</p>
                <p>Status: ${bid.status}</p>
                <small>Bid ID: ${bid.bid_id}</small>
            </div>
        `).join("");

    } catch (error) {
        console.error("My Bids Error:", error);
        container.innerHTML = "<p>Unable to load your bids. Please refresh.</p>";
        totalBids.textContent = "—";
    }

});
