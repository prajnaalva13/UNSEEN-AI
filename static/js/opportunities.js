window.UnseenOpportunities = (() => {

    const categories = {
        career: "Career Path",
        project: "Project Idea",
        learning: "Learning Path",
        business: "Business Idea"
    };

    let opportunities = [];
    let activeCategory = "all";

    function element(tag, className, content) {

        const node = document.createElement(tag);

        if (className) {
            node.className = className;
        }

        if (typeof content === "string") {
            node.textContent = content;
        }

        return node;
    }


    function createExplanation(opportunity) {

        const details = element(
            "details",
            "recommendation-details"
        );

        details.appendChild(element(
            "summary",
            "recommendation-summary",
            "Why explore this opportunity?"
        ));

        const content = element(
            "div",
            "recommendation-content"
        );

        const reason =
            typeof opportunity.reason === "string" &&
            opportunity.reason.trim()
                ? opportunity.reason
                : "No supporting explanation is available yet.";

        content.appendChild(element(
            "p",
            "recommendation-reason",
            reason
        ));

        const steps = Array.isArray(opportunity.action_steps)
            ? opportunity.action_steps.filter(step =>
                typeof step === "string" && step.trim()
            )
            : [];

        if (steps.length) {

            content.appendChild(element(
                "h4",
                "recommendation-heading",
                "How to get started"
            ));

            const list = element(
                "ol",
                "recommendation-steps"
            );

            steps.forEach(step => {

                list.appendChild(element(
                    "li",
                    "",
                    step
                ));
            });

            content.appendChild(list);
        }

        content.appendChild(element(
            "p",
            "recommendation-disclaimer",
            "This is an exploratory suggestion, not a " +
            "verified assessment of your abilities or suitability."
        ));

        details.appendChild(content);

        return details;
    }

    function createCard(opportunity) {

        const card = element(
            "article",
            "opportunity-item"
        );

        const category = element(
            "span",
            "opportunity-category",
            categories[opportunity.category]
        );

        card.appendChild(category);

        card.appendChild(element(
            "h3",
            "opportunity-title",
            opportunity.title
        ));

        card.appendChild(element(
            "p",
            "opportunity-description",
            opportunity.description
        ));

        if (
            Array.isArray(opportunity.action_steps) &&
            opportunity.action_steps.length &&
            typeof opportunity.action_steps[0] === "string"
        ) {

            const nextStep = element(
                "div",
                "opportunity-next-step"
            );

            nextStep.appendChild(element(
                "strong",
                "",
                "Potential next step"
            ));

            nextStep.appendChild(element(
                "p",
                "",
                opportunity.action_steps[0]
            ));

            card.appendChild(nextStep);
        }

        card.appendChild(
            createExplanation(opportunity)
        );

        return card;
    }

    function updateFilters() {

        document.querySelectorAll(
            ".opportunity-filter"
        ).forEach(button => {

            const selected =
                button.dataset.category === activeCategory;

            button.classList.toggle(
                "active",
                selected
            );

            button.setAttribute(
                "aria-pressed",
                String(selected)
            );
        });
    }

    function render() {

        const container = document.getElementById(
            "opportunities-results"
        );

        if (!container) return;

        container.replaceChildren();

        const filtered = opportunities.filter(item =>
            activeCategory === "all" ||
            item.category === activeCategory
        );

        if (!filtered.length) {

            container.appendChild(element(
                "div",
                "discovery-empty",
                "No opportunities available in this category."
            ));

            updateFilters();

            return;
        }

        filtered.forEach(item => {
            container.appendChild(createCard(item));
        });

        updateFilters();
    }

    function setOpportunities(items) {

        opportunities = Array.isArray(items)
            ? items.filter(item =>
                item &&
                typeof item.title === "string" &&
                typeof item.description === "string" &&
                Object.hasOwn(categories, item.category)
            )
            : [];

        activeCategory = "all";

        render();
    }

    function setCategory(category) {

        if (
            category !== "all" &&
            !Object.hasOwn(categories, category)
        ) return;

        activeCategory = category;

        render();
    }

    document.addEventListener("DOMContentLoaded", () => {

        document.querySelectorAll(
            ".opportunity-filter"
        ).forEach(button => {

            button.addEventListener("click", () => {

                setCategory(button.dataset.category);
            });
        });
    });

    return {
        setOpportunities,
        setCategory
    };

})();
