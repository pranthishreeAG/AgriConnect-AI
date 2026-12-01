
document.addEventListener("DOMContentLoaded", function () {

    const productDetails = document.getElementById("productDetails");
    const bidSection = document.getElementById("bidSection");
    const bidForm = document.getElementById("bidForm");

    // Run only on the product details page
    if (!productDetails || !bidSection || !bidForm) return;

    const bidMessage = document.getElementById("bidMessage");

    const productId = window.location.pathname.split("/").pop();

    let currentProduct = null;

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    // Load product information
    async function loadProduct() {

        try {

            const response = await fetch(
                `/api/products/${encodeURIComponent(productId)}`,
                { credentials: "same-origin" }
            );

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Unable to load product."
                );
            }

            currentProduct = result.data.product;

            const product = currentProduct;

            const image = product.image_path
                ? `<img src="/${escapeHTML(product.image_path)}"
                        alt="${escapeHTML(product.crop_name)}"
                        class="product-detail-image">`
                : `<div class="product-placeholder">🌾</div>`;

            productDetails.innerHTML = `
                <div class="product-detail-card">

                    ${image}

                    <div class="product-detail-content">

                        <h1>${escapeHTML(product.crop_name)}</h1>

                        <p>
                            ${escapeHTML(
                                product.description || "No description provided."
                            )}
                        </p>

                        <h3>
                            ₹${escapeHTML(product.expected_price)}
                            / ${escapeHTML(product.unit)}
                        </h3>

                        <p>
                            <strong>Minimum Price:</strong>
                            ₹${escapeHTML(product.minimum_price)}
                            / ${escapeHTML(product.unit)}
                        </p>

                        <p>
                            <strong>Available Quantity:</strong>
                            ${escapeHTML(product.quantity)}
                            ${escapeHTML(product.unit)}
                        </p>

                        <p>
                            <strong>Quality Grade:</strong>
                            ${escapeHTML(product.quality_grade)}
                        </p>

                        <p>
                            <strong>Location:</strong>
                            ${escapeHTML(product.location)}
                        </p>

                        <p>
                            <strong>Harvest Date:</strong>
                            ${escapeHTML(product.harvest_date || "Not provided")}
                        </p>

                        <p>
                            <strong>Status:</strong>
                            ${escapeHTML(product.status)}
                        </p>

                    </div>
                </div>
            `;

            if (product.status === "open") {

                bidSection.hidden = false;

                document.getElementById("bidQuantity").max =
                    product.quantity;

            } else {

                bidSection.hidden = true;

            }

        } catch (error) {

            productDetails.innerHTML = `
                <div class="empty-state">
                    <h3>Unable to load product</h3>
                    <p>${escapeHTML(error.message)}</p>
                </div>
            `;

        }
    }

    // Submit buyer bid
    bidForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        if (!currentProduct) return;

        const bidAmount = Number(
            document.getElementById("bidAmount").value
        );

        const quantity = Number(
            document.getElementById("bidQuantity").value
        );

        if (!Number.isFinite(bidAmount) || bidAmount <= 0) {
            bidMessage.textContent = "Enter a valid bid amount.";
            return;
        }

        if (bidAmount < Number(currentProduct.minimum_price)) {
            bidMessage.textContent =
                "Your bid must meet the farmer's minimum price.";
            return;
        }

        if (
            !Number.isFinite(quantity) ||
            quantity <= 0 ||
            quantity > Number(currentProduct.quantity)
        ) {
            bidMessage.textContent =
                "Enter a valid quantity within the available stock.";
            return;
        }

        bidMessage.textContent = "Submitting your bid...";

        try {

            const response = await fetch("/api/bids", {

                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    product_id: currentProduct.product_id,
                    bid_amount: bidAmount,
                    quantity: quantity
                })

            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Unable to submit bid."
                );
            }

            bidMessage.textContent =
                "Your bid was submitted successfully!";

            bidForm.reset();

        } catch (error) {

            bidMessage.textContent = error.message;

        }

    });

    loadProduct();

});
