"use strict";

window.UnseenHistory = (() => {
    const STORAGE_KEY = "unseen_ai_conversations_v1";
    const ACTIVE_KEY = "unseen_ai_active_conversation";

    let conversations = [];
    let activeId = null;

    function load() {
        try {
            const saved = JSON.parse(
                sessionStorage.getItem(STORAGE_KEY) || "[]"
            );

            conversations = Array.isArray(saved)
                ? saved.filter(item =>
                    item &&
                    typeof item.id === "string" &&
                    typeof item.title === "string" &&
                    Array.isArray(item.messages)
                )
                : [];

            activeId = sessionStorage.getItem(ACTIVE_KEY);

            if (!conversations.some(item => item.id === activeId)) {
                activeId = null;
            }
        } catch {
            conversations = [];
            activeId = null;
        }
    }

    function save() {
        try {
            sessionStorage.setItem(
                STORAGE_KEY,
                JSON.stringify(conversations)
            );

            if (activeId) {
                sessionStorage.setItem(ACTIVE_KEY, activeId);
            } else {
                sessionStorage.removeItem(ACTIVE_KEY);
            }
        } catch (error) {
            console.warn("Conversation storage unavailable.", error);
        }
    }

    function create() {
        const conversation = {
            id: crypto.randomUUID(),
            title: "New discovery",
            messages: [],
            createdAt: new Date().toISOString(),
            updatedAt: new Date().toISOString()
        };

        conversations.unshift(conversation);
        activeId = conversation.id;

        save();

        return conversation;
    }

    function getActive() {
        return conversations.find(
            item => item.id === activeId
        ) || null;
    }

    function select(id) {
        const conversation = conversations.find(
            item => item.id === id
        );

        if (!conversation) {
            return null;
        }

        activeId = id;
        save();

        return conversation;
    }

    function remove(id) {
        conversations = conversations.filter(
            item => item.id !== id
        );

        if (activeId === id) {
            activeId = conversations[0]?.id || null;
        }

        save();
    }

    function addMessage(role, content) {
        if (!["user", "assistant"].includes(role)) {
            throw new Error("Invalid message role.");
        }

        if (typeof content !== "string" || !content.trim()) {
            throw new Error("Invalid message content.");
        }

        const conversation = getActive() || create();

        const message = {
            id: crypto.randomUUID(),
            role,
            content: content.trim(),
            timestamp: new Date().toISOString()
        };

        conversation.messages.push(message);

        if (
            role === "user" &&
            conversation.title === "New discovery"
        ) {
            conversation.title =
                content.trim().slice(0, 45);
        }

        conversation.updatedAt = new Date().toISOString();

        save();

        return message;
    }

    function list() {
        return [...conversations].sort(
            (a, b) =>
                new Date(b.updatedAt) -
                new Date(a.updatedAt)
        );
    }

    load();

    return {
        create,
        select,
        remove,
        getActive,
        addMessage,
        list
    };
})();
