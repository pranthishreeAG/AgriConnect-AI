
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("marketPriceForm");

    if (!form) return;

    form.addEventListener("submit", addMarketPrice);
});

async function addMarketPrice(event) {
    event.preventDefault();

    const message = document.getElementById("formMessage");
    const button = event.target.querySelector('button[type="submit"]');

    const marketPrice = {
        crop_name: document.getElementById("cropName").value.trim(),
        market_name: document.getElementById("marketName").value.trim(),
        district: document.getElementById("district").value.trim(),
        state: document.getElementById("state").value.trim(),
        min_price: document.getElementById("minPrice").value,
        max_price: document.getElementById("maxPrice").value,
        modal_price: document.getElementById("modalPrice").value,
        price_unit: document.getElementById("priceUnit").value,
        recorded_date: document.getElementById("recordedDate").value,
        source: document.getElementById("source").value.trim()
    };

    button.disabled = true;
    button.textContent = "Adding...";

    message.textContent = "";

    try {
        const response = await fetch("/api/market-prices", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            credentials: "same-origin",
            body: JSON.stringify(marketPrice)
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to add market price");
        }

        message.className = "mt-3 alert alert-success";
        message.textContent = "Market price added successfully!";

        event.target.reset();

    } catch (error) {
        message.className = "mt-3 alert alert-danger";
        message.textContent = error.message;

    } finally {
        button.disabled = false;
        button.textContent = "Add Market Price";
    }
}
