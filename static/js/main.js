
document.addEventListener("DOMContentLoaded", function () {

    // Highlight the active navigation link
    const currentPath = window.location.pathname;

    document.querySelectorAll(".navbar-nav .nav-link").forEach(link => {
        const linkPath = new URL(link.href, window.location.origin).pathname;

        if (linkPath === currentPath) {
            link.classList.add("active");
            link.setAttribute("aria-current", "page");
        }
    });

    // Automatically close Bootstrap mobile navigation after clicking a link
    const navbarCollapse = document.querySelector(".navbar-collapse");

    if (navbarCollapse && typeof bootstrap !== "undefined") {
        document.querySelectorAll(".navbar-collapse .nav-link").forEach(link => {
            link.addEventListener("click", function () {
                if (navbarCollapse.classList.contains("show")) {
                    bootstrap.Collapse.getOrCreateInstance(navbarCollapse).hide();
                }
            });
        });
    }

    // Show/hide password fields
    document.querySelectorAll("[data-toggle-password]").forEach(button => {
        button.addEventListener("click", function () {
            const input = document.getElementById(
                button.dataset.togglePassword
            );

            if (!input) return;

            input.type = input.type === "password" ? "text" : "password";

            button.textContent =
                input.type === "password" ? "Show" : "Hide";
        });
    });

    // Display current year in footer
    const yearElement = document.getElementById("currentYear");

    if (yearElement) {
        yearElement.textContent = new Date().getFullYear();
    }

});
```