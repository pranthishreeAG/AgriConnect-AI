
document.addEventListener("DOMContentLoaded", function () {

    const productContainer = document.getElementById("productContainer");
    const filterForm = document.getElementById("marketFilterForm");

    if (!productContainer || !filterForm) return;

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    async function loadProducts(filters = {}) {

        productContainer.innerHTML = "<p>Loading products...</p>";

        const params = new URLSearchParams();

        Object.entries(filters).forEach(([key, value]) => {
            if (value.trim()) {
                params.append(key, value.trim());
            }
        });

        try {
            const response = await fetch(
                `/api/products?${params.toString()}`,
                { credentials: "same-origin" }
            );

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to load products.");
            }

            const products = result.data.products;

            if (!Array.isArray(products) || products.length === 0) {
                productContainer.innerHTML = `
                    <div class="empty-state">
                        <h3>No crops found</h3>
                        <p>Try changing your search filters.</p>
                    </div>`;
                return;
            }

            productContainer.innerHTML = products.map(product => {

                const image = product.image_path
                    ? `<img src="/${escapeHTML(product.image_path)}"
                            alt="${escapeHTML(product.crop_name)}">`
                    : `<div class="product-placeholder">🌾</div>`;

                return `
                    <div class="product-card">
                        ${image}

                        <div class="product-card-content">
                            <h3>${escapeHTML(product.crop_name)}</h3>

                            <p><strong>Quantity:</strong>
                                ${escapeHTML(product.quantity)}
                                ${escapeHTML(product.unit)}</p>

                            <p><strong>Expected Price:</strong>
                                ₹${escapeHTML(product.expected_price)}
                                / ${escapeHTML(product.unit)}</p>

                            <p><strong>Quality:</strong>
                                ${escapeHTML(product.quality_grade)}</p>

                            <p><strong>Location:</strong>
                                ${escapeHTML(product.location)}</p>

                            <a href="/product/${encodeURIComponent(product.product_id)}"
                               class="btn btn-success">
                                View Details
                            </a>
                        </div>
                    </div>`;
            }).join("");

        } catch (error) {
            productContainer.innerHTML = `
                <div class="empty-state">
                    <h3>Unable to load products</h3>
                    <p>${escapeHTML(error.message)}</p>
                </div>`;
        }
    }

    filterForm.addEventListener("submit", function (event) {
        event.preventDefault();

        loadProducts({
            crop_name: document.getElementById("cropName").value,
            district: document.getElementById("district").value,
            state: document.getElementById("state").value,
            quality_grade: document.getElementById("qualityGrade").value
        });
    });

    filterForm.addEventListener("reset", function () {
        setTimeout(() => loadProducts(), 0);
    });

    loadProducts();

});
