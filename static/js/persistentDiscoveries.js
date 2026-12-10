// LOCAL_DISCOVERY_DASHBOARD
"use strict";

window.UnseenPersistentDiscoveries = (() => {

    let selectedId = null;
    let snapshot = null;
    let requestVersion = 0;
    let busy = false;
    let previewAllowed = false;
    const pendingGenerations = new Set();

    function applicationMode() {
        return document.getElementById(
            "discovery-app-mode"
        )?.textContent.trim() || "mock";
    }

    function localDiscoveryEngine() {
        return document.getElementById(
            "discovery-processing-mode"
        )?.textContent.trim() === "local";
    }

    function liveMode() {
        return applicationMode() === "live";
    }

    function button() {

        return document.getElementById(
            "load-discovery-preview"
        );
    }

    function setStatus(message) {

        const status = document.getElementById(
            "discovery-preview-status"
        );

        if (status) {
            status.textContent = message;
        }
    }

    function updateButton() {

        const control = button();

        if (!control) return;

        control.disabled =
            busy ||
            !selectedId ||
            !previewAllowed ||
            pendingGenerations.has(selectedId) ||
            !["mock", "live"].includes(applicationMode()) ||
            Boolean(snapshot);

        control.textContent = snapshot
            ? "Saved discoveries loaded"
            : liveMode()
                ? "Generate personalized discoveries"
                : "Generate local discoveries";
    }

    function setBusy(value) {

        busy = value;

        updateButton();
    }

    function clearResults() {

        snapshot = null;

        window.UnseenDiscoveries.renderStrengths([]);
        window.UnseenDiscoveries.renderInterests([]);

        window.UnseenOpportunities.setOpportunities([]);

        window.UnseenConnections.renderConnections([]);

        window.UnseenRoadmap.setRoadmap([]);

        updateButton();
    }

    function validSnapshot(value, conversationId) {

        if (
            !value ||
            value.conversation_id !== conversationId ||
            !window.UnseenDiscoveryNavigation
                .validConversationId(value.revision) ||
            !value.result ||
            !Array.isArray(value.completed_tasks)
        ) {
            return false;
        }

        const result = value.result;

        if (typeof result.is_personalized !== "boolean") {
            return false;
        }

        return [
            "hidden_strengths",
            "interests",
            "opportunities",
            "unexpected_connections",
            "action_roadmap",
        ].every(key => Array.isArray(result[key]));
    }

    function renderSnapshot(value) {

        if (!validSnapshot(value, selectedId)) {

            throw new Error(
                "Invalid saved discovery result."
            );
        }

        const result = value.result;

        window.UnseenDiscoveries.renderStrengths(
            result.hidden_strengths
        );

        window.UnseenDiscoveries.renderInterests(
            result.interests
        );

        window.UnseenOpportunities.setOpportunities(
            result.opportunities
        );

        window.UnseenConnections.renderConnections(
            result.unexpected_connections
        );

        window.UnseenRoadmap.setRoadmap(
            result.action_roadmap
        );

        snapshot = value;

        if (result.mode === "member2_knowledge_matching") {

            setStatus(
                "Saved personalized knowledge-based discoveries. " +
                "Generated locally without a Gemini request. " +
                "These are possibilities to explore, not verified abilities."
            );

        } else if (result.mode === "local_rule_based") {

            setStatus(
                "Saved personalized rule-based discoveries. " +
                "These are preliminary suggestions, not Gemini-generated " +
                "results or verified assessments."
            );

        } else if (result.is_personalized === true) {

            setStatus(
                "Saved AI-generated discoveries. " +
                "Explore these suggestions rather than treating them " +
                "as verified assessments."
            );

        } else {

            setStatus(
                "Saved example discoveries only. " +
                "These are not personalized results or verified abilities."
            );
        }

        updateButton();

        document.dispatchEvent(
            new CustomEvent(
                "unseen:discovery-loaded",
                {
                    detail: {
                        snapshot: value,
                    },
                }
            )
        );
    }

    async function loadConversation(conversationId) {

        const version = ++requestVersion;

        selectedId = conversationId || null;

        previewAllowed = false;

        clearResults();

        if (!selectedId) {

            setBusy(false);

            setStatus(
                "Select a conversation to view its discoveries."
            );

            return;
        }

        const id = selectedId;

        setBusy(true);

        setStatus("Loading saved discoveries...");

        try {

            const result =
                await window.UnseenDiscoveryAPI.get(id);

            if (version !== requestVersion) return;

            renderSnapshot(result);

        } catch (error) {

            if (version !== requestVersion) return;

            clearResults();

            if (error.status === 404) {

                previewAllowed = true;

                setStatus(
                    liveMode()
                        ? "No saved discoveries yet. Generate insights from your conversation."
                        : "No saved discoveries for this conversation. " +
                          "Generate rule-based insights from your conversation."
                );

            } else {

                setStatus(
                    "Unable to load discoveries. " +
                    "Select the conversation again or refresh the page."
                );
            }

        } finally {

            if (version === requestVersion) {

                setBusy(false);
            }
        }
    }

    async function savePreview() {

        if (
            busy ||
            !selectedId ||
            snapshot ||
            pendingGenerations.has(selectedId) ||
            !["mock", "live"].includes(applicationMode()) ||
            !previewAllowed
        ) {
            return;
        }

        const id = selectedId;
        const personalized = liveMode();

        if (personalized && !localDiscoveryEngine() && !window.confirm(
            "Generate personalized discoveries? Your selected " +
            "conversation may be sent to an external AI provider " +
            "(Google Gemini). Avoid sharing sensitive personal information."
        )) {
            return;
        }

        const version = ++requestVersion;

        pendingGenerations.add(id);
        setBusy(true);

        setStatus(
            personalized
                ? "Generating personalized discoveries..."
                : "Generating local discoveries..."
        );

        try {

            const result = personalized
                ? await window.UnseenDiscoveryAPI.generate(id)
                : await window.UnseenDiscoveryAPI.generateLocal(id);

            if (version !== requestVersion) return;

            renderSnapshot(result);

        } catch (error) {

            if (version !== requestVersion) return;

            if (error.status === 409) {

                await loadConversation(id);

                if (
                    selectedId === id &&
                    error.code === "CONVERSATION_CHANGED" &&
                    !snapshot
                ) {
                    setStatus(
                        "Your conversation changed during generation. " +
                        "Please generate discoveries again."
                    );
                }

                return;
            }

            if (error.code === "INSUFFICIENT_DISCOVERY_INPUT") {

                previewAllowed = true;

                setStatus(
                    "We are just getting to know you! " +
                    "Continue your conversation. Share more about " +
                    "what makes you curious. Then try again."
                );

            } else if (error.status === 503) {

                previewAllowed = false;

                setStatus(
                    personalized
                        ? "The live discovery engine is currently unavailable."
                        : "Local discovery generation is unavailable in this mode."
                );

            } else {

                setStatus(
                    personalized
                        ? "Unable to generate discoveries. Continue your conversation or refresh before retrying."
                        : "Unable to generate local discoveries. Share more about your interests and retry."
                );
            }

        } finally {

            pendingGenerations.delete(id);

            if (version === requestVersion) {
                setBusy(false);
            } else {
                updateButton();
            }
        }
    }

    function getSnapshot() {

        return snapshot;
    }

    function getSelectedId() {

        return selectedId;
    }

    function initialize() {

        const control = button();

        if (!control) return;

        control.disabled = true;

        control.textContent = liveMode()
            ? "Generate personalized discoveries"
            : "Generate local discoveries";

        setStatus("Select a conversation to continue.");

        control.addEventListener(
            "click",
            savePreview
        );

        document.addEventListener(
            "unseen:conversation-selected",
            event => {

                loadConversation(
                    event.detail?.conversationId
                );
            }
        );

        const currentId =
            window.UnseenDiscoverySelection
                .getSelectedId();

        if (currentId) {

            loadConversation(currentId);
        }
    }

    return {
        initialize,
        loadConversation,
        savePreview,
        renderSnapshot,
        getSnapshot,
        getSelectedId,
    };

})();

document.addEventListener("DOMContentLoaded", () => {

    window.UnseenPersistentDiscoveries.initialize();
});
