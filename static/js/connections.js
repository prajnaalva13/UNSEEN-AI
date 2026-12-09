window.UnseenConnections = (() => {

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

    function validConnection(item) {

        return item &&
            typeof item.title === "string" &&
            typeof item.description === "string" &&
            Array.isArray(item.interests) &&
            item.interests.length >= 2 &&
            item.interests.every(
                interest => typeof interest === "string"
            );
    }

    function createConnection(item) {

        const card = element(
            "article",
            "connection-item"
        );

        const interests = element(
            "div",
            "connection-interests"
        );

        item.interests.forEach((interest, index) => {

            if (index > 0) {

                interests.appendChild(element(
                    "span",
                    "connection-plus",
                    "+"
                ));
            }

            interests.appendChild(element(
                "span",
                "connection-chip",
                interest
            ));
        });

        card.appendChild(interests);

        const arrow = element(
            "div",
            "connection-arrow",
            "\u2193"
        );

        arrow.setAttribute("aria-hidden", "true");

        card.appendChild(arrow);

        const result = element(
            "div",
            "connection-result"
        );

        result.appendChild(element(
            "span",
            "connection-label",
            "POSSIBLE OPPORTUNITY"
        ));

        result.appendChild(element(
            "h3",
            "connection-title",
            item.title
        ));

        result.appendChild(element(
            "p",
            "connection-description",
            item.description
        ));

        card.appendChild(result);

        if (typeof item.reason === "string") {

            const explanation = element(
                "div",
                "connection-explanation"
            );

            explanation.appendChild(element(
                "strong",
                "",
                "How these interests connect"
            ));

            explanation.appendChild(element(
                "p",
                "",
                item.reason
            ));

            card.appendChild(explanation);
        }

        if (typeof item.first_step === "string") {

            const action = element(
                "div",
                "connection-action"
            );

            action.appendChild(element(
                "strong",
                "",
                "Try this first"
            ));

            action.appendChild(element(
                "p",
                "",
                item.first_step
            ));

            card.appendChild(action);
        }

        return card;
    }

    function renderConnections(items) {

        const container = document.getElementById(
            "connections-results"
        );

        if (!container) return;

        container.replaceChildren();

        const connections = Array.isArray(items)
            ? items.filter(validConnection)
            : [];

        if (!connections.length) {

            container.appendChild(element(
                "div",
                "discovery-empty",
                "No connections discovered yet."
            ));

            return;
        }

        connections.forEach(item => {

            container.appendChild(
                createConnection(item)
            );
        });
    }

    return {
        renderConnections
    };

})();
