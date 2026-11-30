document.addEventListener("DOMContentLoaded", function () {

    const equipmentContainer =
        document.getElementById("equipmentContainer");

    const equipmentMessage =
        document.getElementById("equipmentMessage");

    const orderForm =
        document.getElementById("equipmentOrderForm");

    const orderMessage =
        document.getElementById("orderMessage");

    const orderModalElement =
        document.getElementById("orderModal");

    const orderModal =
        new bootstrap.Modal(orderModalElement);

    function escapeHTML(value) {
        return String(value ?? "").replace(/[&<>"']/g, char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#039;"
        })[char]);
    }

    function loadEquipment() {

        equipmentContainer.innerHTML = `
            <div class="empty-state">
                <h3>Loading equipment...</h3>
            </div>
        `;

        fetch("/api/equipment", {
            credentials: "same-origin"
        })
        .then(response => response.json().then(result => {
            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Unable to load equipment."
                );
            }
            return result;
        }))
        .then(result => {

            const equipmentList = Array.isArray(result.data)
                ? result.data
                : [];

            if (equipmentList.length === 0) {
                equipmentContainer.innerHTML = `
                    <div class="empty-state">
                        <h3>No equipment available</h3>
                        <p>Equipment listings will appear here when available.</p>
                    </div>
                `;
                return;
            }

            equipmentContainer.innerHTML = equipmentList.map(item => {

                const image = item.image_path
                    ? `<img src="/${escapeHTML(item.image_path)}"
                            alt="${escapeHTML(item.name)}">`
                    : `<div class="product-placeholder">🚜</div>`;

                const discount = Number(item.discount_percent) || 0;

                const available =
                    item.status === "available" &&
                    Number(item.stock_quantity) > 0;

                return `
                    <div class="product-card">

                        ${image}

                        <div class="product-card-content">

                            <h3>${escapeHTML(item.name)}</h3>

                            <p>${escapeHTML(item.description)}</p>

                            <p>
                                <strong>Category:</strong>
                                ${escapeHTML(item.category)}
                            </p>

                            <h4>₹${escapeHTML(item.price)}</h4>

                            ${discount > 0 ? `
                                <p>
                                    <strong>Discount:</strong>
                                    ${discount}%
                                </p>
                            ` : ""}

                            <p>
                                <strong>Available Stock:</strong>
                                ${escapeHTML(item.stock_quantity)}
                            </p>

                            <p>
                                <strong>Sponsored by:</strong>
                                ${escapeHTML(item.sponsor_name || "Not specified")}
                            </p>

                            <p>
                                <strong>Reward Points Required:</strong>
                                ${escapeHTML(item.points_required || 0)}
                            </p>

                            <button
                                class="btn btn-success order-button"
                                data-id="${escapeHTML(item.equipment_id)}"
                                data-name="${escapeHTML(item.name)}"
                                data-stock="${escapeHTML(item.stock_quantity)}"
                                ${!available ? "disabled" : ""}>

                                ${available
                                    ? "Order Equipment"
                                    : "Currently Unavailable"}

                            </button>

                        </div>
                    </div>
                `;

            }).join("");

        })
        .catch(error => {

            equipmentContainer.innerHTML = `
                <div class="empty-state">
                    <h3>Unable to load equipment</h3>
                    <p>${escapeHTML(error.message)}</p>
                </div>
            `;

        });
    }

    // Open equipment order modal
    equipmentContainer.addEventListener("click", function (event) {

        const button = event.target.closest(".order-button");

        if (!button || button.disabled) return;

        document.getElementById("equipmentId").value =
            button.dataset.id;

        document.getElementById("selectedEquipment").textContent =
            button.dataset.name;

        const quantityInput =
            document.getElementById("orderQuantity");

        quantityInput.value = 1;
        quantityInput.max = button.dataset.stock;

        orderMessage.textContent = "";

        orderModal.show();

    });

    // Submit equipment order
    orderForm.addEventListener("submit", async function (event) {

        event.preventDefault();

        const equipmentId =
            Number(document.getElementById("equipmentId").value);

        const quantity =
            Number(document.getElementById("orderQuantity").value);

        const maxStock =
            Number(document.getElementById("orderQuantity").max);

        if (
            !Number.isInteger(equipmentId) ||
            equipmentId <= 0 ||
            !Number.isInteger(quantity) ||
            quantity <= 0 ||
            quantity > maxStock
        ) {
            orderMessage.textContent =
                "Please enter a valid quantity within available stock.";
            return;
        }

        orderMessage.textContent = "Placing your order...";

        try {

            const response = await fetch("/api/equipment/orders", {

                method: "POST",

                credentials: "same-origin",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    equipment_id: equipmentId,
                    quantity: quantity
                })

            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(
                    result.message || "Unable to place order."
                );
            }

            orderMessage.textContent =
                "Your equipment order was placed successfully!";

            orderForm.reset();

            setTimeout(() => {
                orderModal.hide();
                loadEquipment();
            }, 1200);

        } catch (error) {

            orderMessage.textContent = error.message;

        }

    });

    loadEquipment();

});