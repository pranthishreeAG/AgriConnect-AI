
document.addEventListener("DOMContentLoaded", loadAdminEquipmentOrders);

async function loadAdminEquipmentOrders() {
    const container = document.getElementById("adminEquipmentOrders");

    try {
        const response = await fetch("/api/admin/equipment-orders", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!result.success) {
            container.textContent = result.message || "Unable to load orders.";
            return;
        }

        const orders = result.data.orders || [];

        if (orders.length === 0) {
            container.innerHTML = "<p>No equipment orders found.</p>";
            return;
        }

        container.innerHTML = orders.map(order => `
            <div class="card shadow-sm p-3 mb-3">
                <h5>${order.equipment_name}</h5>
                <p><strong>Order ID:</strong> ${order.equipment_order_id}</p>
                <p><strong>Farmer:</strong> ${order.farmer_name}</p>
                <p><strong>Email:</strong> ${order.farmer_email}</p>
                <p><strong>Phone:</strong> ${order.farmer_phone || "Not provided"}</p>
                <p><strong>Delivery Address:</strong> ${order.delivery_address || "Not provided"}</p>
                <p><strong>Quantity:</strong> ${order.quantity}</p>
                <p><strong>Total:</strong> ₹${order.total_amount}</p>
                <p><strong>Status:</strong> ${order.status}</p>

                <div class="d-flex gap-2 flex-wrap">
                    ${order.status === "pending" ? `
                        <button class="btn btn-success"
                            onclick="updateEquipmentOrder(${order.equipment_order_id}, 'confirmed')">
                            Confirm Order
                        </button>
                    ` : ""}

                    ${order.status === "confirmed" ? `
                        <button class="btn btn-primary"
                            onclick="updateEquipmentOrder(${order.equipment_order_id}, 'shipped')">
                            Mark Shipped
                        </button>
                    ` : ""}

                    ${order.status === "shipped" ? `
                        <button class="btn btn-info"
                            onclick="updateEquipmentOrder(${order.equipment_order_id}, 'delivered')">
                            Mark Delivered
                        </button>
                    ` : ""}
                </div>
            </div>
        `).join("");

    } catch (error) {
        console.error(error);
        container.textContent = "Error loading equipment orders.";
    }
}

async function updateEquipmentOrder(orderId, status) {
    try {
        const response = await fetch(
            `/api/admin/equipment-orders/${orderId}/status`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "same-origin",
                body: JSON.stringify({ status })
            }
        );

        const result = await response.json();

        if (!result.success) {
            alert(result.message || "Unable to update order.");
            return;
        }

        alert("Order status updated successfully!");
        loadAdminEquipmentOrders();

    } catch (error) {
        console.error(error);
        alert("Something went wrong.");
    }
}
