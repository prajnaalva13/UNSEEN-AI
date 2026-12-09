"use strict";

window.UnseenHistory = (() => {
    const ACTIVE_KEY = "unseen_ai_persistent_active";

    let conversations = [];
    let activeId = null;

    function rememberActive() {
        try {
            if (activeId) {
                localStorage.setItem(ACTIVE_KEY, activeId);
            } else {
                localStorage.removeItem(ACTIVE_KEY);
            }
        } catch {
            // Storage preferences are optional.
        }
    }

    function normalize(item) {
        return {
            ...item,
            createdAt: item.created_at,
            updatedAt: item.updated_at,
            messages: Array.isArray(item.messages)
                ? item.messages
                : []
        };
    }

    async function refresh() {
        const records = await window.UnseenDatabase.list();

        conversations = records.map(item => {
            const existing = conversations.find(
                old => old.id === item.id
            );

            return normalize({
                ...item,
                messages: existing?.messages || []
            });
        });

        if (!conversations.some(item => item.id === activeId)) {
            activeId = null;
        }

        return conversations;
    }

    async function initialize() {
        try {
            activeId = localStorage.getItem(ACTIVE_KEY);
        } catch {
            activeId = null;
        }

        await refresh();

        if (activeId) {
            await select(activeId);
        } else if (conversations.length) {
            await select(conversations[0].id);
        }

        rememberActive();
    }

    async function create() {
        const record = await window.UnseenDatabase.create();

        const conversation = normalize(record);

        conversations.unshift(conversation);
        activeId = conversation.id;

        rememberActive();

        return conversation;
    }

    function getActive() {
        return conversations.find(
            item => item.id === activeId
        ) || null;
    }

    async function select(id) {
        const record = await window.UnseenDatabase.get(id);
        const conversation = normalize(record);

        const index = conversations.findIndex(
            item => item.id === id
        );

        if (index >= 0) {
            conversations[index] = conversation;
        } else {
            conversations.unshift(conversation);
        }

        activeId = id;
        rememberActive();

        return conversation;
    }

    async function remove(id) {
        await window.UnseenDatabase.remove(id);

        conversations = conversations.filter(
            item => item.id !== id
        );

        if (activeId === id) {
            activeId = null;
            rememberActive();

            if (conversations.length) {
                await select(conversations[0].id);
            }
        }

        rememberActive();
    }

    function addMessage(role, content) {
        const conversation = getActive();

        if (!conversation) {
            throw new Error("No active conversation.");
        }

        if (!["user", "assistant"].includes(role)) {
            throw new Error("Invalid message role.");
        }

        if (typeof content !== "string" || !content.trim()) {
            throw new Error("Invalid message content.");
        }

        const message = {
            id: crypto.randomUUID(),
            role,
            content: content.trim(),
            timestamp: new Date().toISOString()
        };

        conversation.messages.push(message);

        return message;
    }

    function list() {
        return [...conversations];
    }

    return {
        initialize,
        refresh,
        create,
        select,
        remove,
        getActive,
        addMessage,
        list
    };
})();
