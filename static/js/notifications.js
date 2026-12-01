
document.addEventListener("DOMContentLoaded", loadNotifications);

async function loadNotifications() {
    const container = document.getElementById("notificationsContainer");
    const status = document.getElementById("notificationStatus");

    try {
        const response = await fetch("/api/notifications", {
            credentials: "same-origin"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to load notifications");
        }

        const notifications = result.data.notifications || [];

        status.textContent = "";

        if (notifications.length === 0) {
            status.textContent = "You have no notifications yet.";
            return;
        }

        container.innerHTML = notifications.map(notification => `
            <div class="border rounded p-3 mb-3 ${Number(notification.is_read) === 0 ? 'bg-light' : ''}">
                <div class="d-flex justify-content-between flex-wrap gap-2">
                    <h5 class="text-success mb-1">
                        ${escapeHTML(notification.title)}
                    </h5>

                    ${Number(notification.is_read) === 0
                        ? '<span class="badge bg-warning text-dark">New</span>'
                        : '<span class="badge bg-secondary">Read</span>'}
                </div>

                <p class="mb-2">
                    ${escapeHTML(notification.message)}
                </p>

                <small class="text-muted">
                    ${escapeHTML(notification.notification_type || "General")}
                    | ${new Date(notification.created_at).toLocaleString()}
                </small>

                ${Number(notification.is_read) === 0 ? `
                    <div class="mt-2">
                        <button class="btn btn-sm btn-outline-success"
                                onclick="markNotificationRead(${Number(notification.notification_id)})">
                            Mark as Read
                        </button>
                    </div>
                ` : ""}
            </div>
        `).join("");

    } catch (error) {
        status.textContent = error.message;
        status.className = "text-center text-danger";
    }
}


async function markNotificationRead(notificationId) {
    try {
        const response = await fetch(
            `/api/notifications/${notificationId}/read`,
            {
                method: "PUT",
                credentials: "same-origin"
            }
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to update notification");
        }

        loadNotifications();

    } catch (error) {
        alert(error.message);
    }
}


function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}
