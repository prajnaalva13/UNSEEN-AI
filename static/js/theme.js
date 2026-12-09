
(function () {
    let theme = "dark";

    try {
        theme = localStorage.getItem("unseen-theme") || "dark";
    } catch (error) {}

    if (theme !== "light") theme = "dark";

    document.documentElement.dataset.theme = theme;

    document.addEventListener("DOMContentLoaded", () => {
        const button = document.createElement("button");

        button.id = "theme-toggle";
        button.type = "button";
        button.className = "theme-toggle";

        function updateButton() {
            const light =
                document.documentElement.dataset.theme === "light";

            button.textContent = light ? "?" : "?";
            button.title = light
                ? "Switch to dark mode"
                : "Switch to light mode";

            button.setAttribute("aria-label", button.title);
        }

        button.addEventListener("click", () => {
            const next =
                document.documentElement.dataset.theme === "light"
                    ? "dark"
                    : "light";

            document.documentElement.dataset.theme = next;

            try {
                localStorage.setItem("unseen-theme", next);
            } catch (error) {}

            updateButton();
        });

        document.body.appendChild(button);
        updateButton();
    });
})();
