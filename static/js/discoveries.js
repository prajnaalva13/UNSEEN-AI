window.UnseenDiscoveries = (() => {

    function createElement(tag, className, content) {

        const element = document.createElement(tag);

        if (className) {
            element.className = className;
        }

        if (typeof content === "string") {
            element.textContent = content;
        }

        return element;
    }

    function renderStrengths(strengths) {

        const container = document.getElementById(
            "strengths-results"
        );

        if (!container) return;

        container.replaceChildren();

        if (!Array.isArray(strengths) || !strengths.length) {

            container.appendChild(createElement(
                "div",
                "discovery-empty",
                "No discoveries yet."
            ));

            return;
        }

        strengths.forEach(strength => {

            if (
                !strength ||
                typeof strength.title !== "string"
            ) return;

            const card = createElement(
                "article",
                "strength-item"
            );

            card.appendChild(createElement(
                "h3",
                "strength-title",
                strength.title
            ));

            card.appendChild(createElement(
                "p",
                "strength-description",
                strength.description || ""
            ));

            if (strength.evidence) {

                card.appendChild(createElement(
                    "p",
                    "strength-evidence",
                    strength.evidence
                ));
            }

            container.appendChild(card);
        });
    }

    function renderInterests(interests) {

        const container = document.getElementById(
            "interests-results"
        );

        if (!container) return;

        container.replaceChildren();

        if (!Array.isArray(interests) || !interests.length) {

            container.appendChild(createElement(
                "div",
                "discovery-empty",
                "No interests discovered yet."
            ));

            return;
        }

        const list = createElement(
            "div",
            "interest-list"
        );

        interests.forEach(interest => {

            if (typeof interest !== "string") return;

            list.appendChild(createElement(
                "span",
                "interest-chip",
                interest
            ));
        });

        container.appendChild(list);
    }

    async function loadPreview() {

        const button = document.getElementById(
            "load-discovery-preview"
        );

        const status = document.getElementById(
            "discovery-preview-status"
        );

        if (!button || !status) return;

        button.disabled = true;

        status.textContent = "Loading example discoveries...";

        const controller = new AbortController();

        const timeout = setTimeout(
            () => controller.abort(),
            15000
        );

        try {

            const response = await fetch(
                "/api/discovery/preview",
                {
                    cache: "no-store",
                    signal: controller.signal
                }
            );

            const result = await response.json();

            if (
                !response.ok ||
                !result.success ||
                !result.data
            ) {

                throw new Error("Preview unavailable.");
            }

            renderStrengths(
                result.data.hidden_strengths
            );

            renderInterests(
                result.data.interests
            );

            window.UnseenOpportunities.setOpportunities(
                result.data.opportunities
            );

            window.UnseenConnections.renderConnections(
                result.data.unexpected_connections
            );

            window.UnseenRoadmap.setRoadmap(
                result.data.action_roadmap
            );

            status.textContent =
                "Example discoveries only. These are not " +
                "personalized results or verified abilities.";

        } catch (error) {

            status.textContent =
                "Unable to load the example discoveries. " +
                "Please try again.";

        } finally {

            clearTimeout(timeout);

            button.disabled = false;
        }
    }

    return {
        renderStrengths,
        renderInterests,
        loadPreview
    };

})();


document.addEventListener("DOMContentLoaded", () => {

    if (window.UnseenPersistentDiscoveries) return;


    const button = document.getElementById(
        "load-discovery-preview"
    );

    if (button) {

        button.addEventListener(
            "click",
            window.UnseenDiscoveries.loadPreview
        );
    }
});
