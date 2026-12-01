
let marketChart = null;

document.addEventListener("DOMContentLoaded", loadMarketPrices);

async function loadMarketPrices() {
    const container = document.getElementById("marketPricesContainer");
    const status = document.getElementById("marketStatus");

    status.textContent = "Loading market prices...";
    container.innerHTML = "";

    const params = new URLSearchParams();

    const crop = document.getElementById("cropFilter").value.trim();
    const district = document.getElementById("districtFilter").value.trim();
    const state = document.getElementById("stateFilter").value.trim();
    const market = document.getElementById("marketFilter").value.trim();

    if (crop) params.append("crop_name", crop);
    if (district) params.append("district", district);
    if (state) params.append("state", state);
    if (market) params.append("market_name", market);

    try {
        const response = await fetch(
            `/api/market-prices?${params.toString()}`
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to load market prices");
        }

        const prices = result.data?.market_prices || [];

        if (prices.length === 0) {
            status.textContent = "No market prices found.";
            updateChart([]);
            return;
        }

        status.textContent = `${prices.length} market price record(s) found.`;

        prices.forEach(price => {
            const card = document.createElement("div");
            card.className = "col-md-6 col-lg-4";

            const formatPrice = value =>
                value === null || value === undefined
                    ? "Not available"
                    : `₹${Number(value).toLocaleString("en-IN")}`;

            const date = price.recorded_date
                ? new Date(price.recorded_date).toLocaleDateString("en-IN")
                : "Not available";

            card.innerHTML = `
                <div class="card h-100 shadow-sm border-0">
                    <div class="card-body">
                        <h5 class="text-success fw-bold">
                            ${escapeHTML(price.crop_name)}
                        </h5>

                        <p class="text-muted mb-2">
                            ${escapeHTML(price.market_name)}
                        </p>

                        <p class="mb-1">
                            <strong>District:</strong>
                            ${escapeHTML(price.district || "Not available")}
                        </p>

                        <p class="mb-1">
                            <strong>State:</strong>
                            ${escapeHTML(price.state || "Not available")}
                        </p>

                        <hr>

                        <p class="mb-1">
                            <strong>Minimum:</strong>
                            ${formatPrice(price.min_price)}
                        </p>

                        <p class="mb-1">
                            <strong>Maximum:</strong>
                            ${formatPrice(price.max_price)}
                        </p>

                        <p class="mb-1">
                            <strong>Modal Price:</strong>
                            <span class="text-success fw-bold">
                                ${formatPrice(price.modal_price)}
                            </span>
                        </p>

                        <p class="mb-1">
                            <strong>Unit:</strong>
                            ${escapeHTML(price.price_unit || "Not available")}
                        </p>

                        <p class="text-muted small mt-3 mb-0">
                            Recorded: ${date}
                        </p>

                        <p class="text-muted small mb-0">
                            Source: ${escapeHTML(price.source || "Not specified")}
                        </p>
                    </div>
                </div>
            `;

            container.appendChild(card);
        });

        updateChart(prices);

    } catch (error) {
        console.error("Market prices error:", error);
        status.textContent = error.message;
        updateChart([]);
    }
}

function updateChart(prices) {
    const canvas = document.getElementById("marketPriceChart");

    if (marketChart) {
        marketChart.destroy();
        marketChart = null;
    }

    if (prices.length === 0) return;

    const labels = prices.map(price =>
        `${price.crop_name} - ${price.market_name}`
    );

    const values = prices.map(price =>
        Number(price.modal_price) || 0
    );

    marketChart = new Chart(canvas, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Modal Price (₹)",
                data: values
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: true
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: "Price (₹)"
                    }
                }
            }
        }
    });
}

function resetFilters() {
    document.getElementById("cropFilter").value = "";
    document.getElementById("districtFilter").value = "";
    document.getElementById("stateFilter").value = "";
    document.getElementById("marketFilter").value = "";

    loadMarketPrices();
}

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}
