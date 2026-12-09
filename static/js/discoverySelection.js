"use strict";

window.UnseenDiscoverySelection = (() => {

    let conversations = [];
    let selectedId = null;

    function setStatus(message) {

        const status = document.getElementById(
            "discovery-conversation-status"
        );

        if (status) {
            status.textContent = message;
        }
    }

    function updateUrl(id) {

        const url = new URL(window.location.href);

        if (id) {
            url.searchParams.set("conversation_id", id);
        } else {
            url.searchParams.delete("conversation_id");
        }

        window.history.replaceState(
            null,
            "",
            url.pathname + url.search + url.hash
        );
    }

    function selectConversation(id) {

        const conversation = conversations.find(
            item => item.id === id
        );

        selectedId = conversation?.id || null;

        const select = document.getElementById(
            "discovery-conversation-select"
        );

        if (select) {
            select.value = selectedId || "";
        }

        updateUrl(selectedId);

        if (conversation) {

            setStatus(
                "Selected: " +
                (conversation.title || "New conversation")
            );

        } else {

            setStatus(
                "Select a conversation to continue."
            );
        }

        document.dispatchEvent(
            new CustomEvent(
                "unseen:conversation-selected",
                {
                    detail: {
                        conversationId: selectedId,
                    },
                }
            )
        );

        return selectedId;
    }

    function renderOptions() {

        const select = document.getElementById(
            "discovery-conversation-select"
        );

        if (!select) return;

        select.replaceChildren();

        const placeholder =
            document.createElement("option");

        placeholder.value = "";

        placeholder.textContent =
            "Choose a conversation";

        select.appendChild(placeholder);

        conversations.forEach(conversation => {

            const option =
                document.createElement("option");

            option.value = conversation.id;

            option.textContent =
                conversation.title || "New conversation";

            select.appendChild(option);
        });

        select.disabled = conversations.length === 0;
    }

    async function initialize() {

        const select = document.getElementById(
            "discovery-conversation-select"
        );

        if (!select) return;

        select.disabled = true;

        setStatus("Loading your conversations...");

        try {

            const result =
                await window.UnseenDatabase.list();

            if (!Array.isArray(result)) {

                throw new Error(
                    "Invalid conversation list."
                );
            }

            conversations = result.filter(item =>

                item &&
                window.UnseenDiscoveryNavigation
                    .validConversationId(item.id)
            );

            renderOptions();

            if (!conversations.length) {

                selectConversation(null);

                setStatus(
                    "No conversations yet. Start an AI conversation first."
                );

                return;
            }

            const params = new URLSearchParams(
                window.location.search
            );

            const hasRequestedId =
                params.has("conversation_id");

            const requestedId =
                window.UnseenDiscoveryNavigation
                    .getSelectedConversationId();

            const requested = conversations.find(
                item => item.id === requestedId
            );

            if (requested) {

                selectConversation(requested.id);

            } else if (hasRequestedId) {

                selectConversation(null);

                setStatus(
                    "This conversation is unavailable. Choose one of your conversations."
                );

            } else {

                selectConversation(
                    conversations[0].id
                );
            }

        } catch (error) {

            conversations = [];

            renderOptions();

            selectConversation(null);

            setStatus(
                "Unable to load conversations. Please refresh the page."
            );

            console.error(
                "Conversation selection failed:",
                error
            );
        }
    }

    function getSelectedId() {

        return selectedId;
    }

    return {
        initialize,
        selectConversation,
        getSelectedId,
    };

})();

document.addEventListener("DOMContentLoaded", () => {

    const select = document.getElementById(
        "discovery-conversation-select"
    );

    if (!select) return;

    select.addEventListener("change", () => {

        window.UnseenDiscoverySelection
            .selectConversation(select.value);
    });

    window.UnseenDiscoverySelection.initialize();
});
