"use strict";

window.UnseenDiscoveryNavigation = (() => {

    const UUID_PATTERN =
        /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

    function validConversationId(value) {

        return (
            typeof value === "string" &&
            UUID_PATTERN.test(value)
        );
    }

    function buildDiscoveryUrl(conversationId, roadmap = false) {

        const url = new URL(
            "/discoveries",
            window.location.origin
        );

        if (validConversationId(conversationId)) {

            url.searchParams.set(
                "conversation_id",
                conversationId
            );
        }

        if (roadmap) {

            url.hash = "action-roadmap";
        }

        return url.pathname + url.search + url.hash;
    }

    function getSelectedConversationId() {

        const params = new URLSearchParams(
            window.location.search
        );

        const id = params.get("conversation_id");

        return validConversationId(id) ? id : null;
    }

    function getActiveConversationId() {

        const conversation =
            window.UnseenHistory?.getActive();

        const id = conversation?.id;

        return validConversationId(id) ? id : null;
    }

    function navigateToDiscoveries(roadmap = false) {

        window.location.assign(
            buildDiscoveryUrl(
                getActiveConversationId(),
                roadmap
            )
        );
    }

    function initializeChatNavigation() {

        document.querySelectorAll(
            "[data-discovery-navigation]"
        ).forEach(link => {

            link.addEventListener("click", event => {

                if (
                    event.ctrlKey ||
                    event.metaKey ||
                    event.shiftKey ||
                    event.altKey
                ) {
                    return;
                }

                event.preventDefault();

                if (
                    document.body.classList.contains(
                        "ai-thinking"
                    )
                ) {
                    return;
                }

                navigateToDiscoveries(
                    link.dataset.discoveryNavigation === "roadmap"
                );
            });
        });
    }

    return {
        validConversationId,
        buildDiscoveryUrl,
        getSelectedConversationId,
        getActiveConversationId,
        navigateToDiscoveries,
        initializeChatNavigation,
    };

})();

document.addEventListener("DOMContentLoaded", () => {

    window.UnseenDiscoveryNavigation
        .initializeChatNavigation();
});
