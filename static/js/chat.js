"use strict";

document.addEventListener("DOMContentLoaded", async () => {
    const layout = document.querySelector(".chat-layout");
    const toggle = document.getElementById("sidebar-toggle");
    const sidebar = document.getElementById("chat-sidebar");
    const history = document.getElementById("conversation-history");
    const newChat = document.getElementById("new-chat");
    const welcome = document.getElementById("welcome-screen");
    const messages = document.getElementById("messages-container");
    const mobile = window.matchMedia("(max-width: 760px)");

    const store = window.UnseenHistory;
    const approvedConversations = new Set();

    function setSidebar(hidden) {
        layout.classList.toggle("sidebar-hidden", hidden);
        toggle.setAttribute("aria-expanded", String(!hidden));
    }

    function renderHistory() {
        history.replaceChildren();

        const conversations = store.list();
        const active = store.getActive();

        if (!conversations.length) {
            const text = document.createElement("p");
            text.textContent = "No conversations yet.";

            const hint = document.createElement("small");
            hint.textContent = "Your discovery journey begins here.";

            history.append(text, hint);
            return;
        }

        conversations.forEach(conversation => {
            const row = document.createElement("div");
            row.className = "history-item";

            if (active?.id === conversation.id) {
                row.classList.add("active");
            }

            const selectButton = document.createElement("button");

            selectButton.className = "history-select";
            selectButton.textContent = conversation.title;
            selectButton.title = conversation.title;

            selectButton.setAttribute(
                "aria-pressed",
                String(active?.id === conversation.id)
            );

            selectButton.addEventListener("click", async () => {
                if (isProcessing) return;

                setProcessing(true);

                try {
                    await store.select(conversation.id);
                } catch (error) {
                    showChatError(error.message);
                    return;
                } finally {
                    setProcessing(false);
                }

                renderHistory();
                renderConversation();

                if (mobile.matches) {
                    setSidebar(true);
                }
            });

            const deleteButton = document.createElement("button");

            deleteButton.className = "history-delete";
            deleteButton.textContent = "\u00D7";

            deleteButton.setAttribute(
                "aria-label",
                `Delete ${conversation.title}`
            );

            deleteButton.addEventListener("click", async () => {
                if (isProcessing) return;
                if (!window.confirm("Delete this conversation?")) {
                    return;
                }

                setProcessing(true);

                try {
                    await store.remove(conversation.id);
                } catch (error) {
                    showChatError(error.message);
                    return;
                } finally {
                    setProcessing(false);
                }

                renderHistory();
                renderConversation();
            });

            row.append(selectButton, deleteButton);
            history.appendChild(row);
        });
    }

    function renderConversation() {
        const conversation = store.getActive();

        messages.replaceChildren();

        if (!conversation || !conversation.messages.length) {
            welcome.hidden = false;
            return;
        }

        welcome.hidden = true;

        conversation.messages.forEach(message => {
            const element = document.createElement("div");
            element.className = `chat-message ${message.role}`;

            const avatar = document.createElement("div");
            avatar.className = "message-avatar";
            avatar.textContent =
                message.role === "user" ? "U" : "AI";

            const bubble = document.createElement("div");
            bubble.className = "message-bubble";

            const name = document.createElement("strong");
            name.className = "message-name";
            name.textContent =
                message.role === "user" ? "You" : "UNSEEN AI";

            const text = document.createElement(
                message.role === "assistant" ? "div" : "p"
            );

            text.className = "message-text";

            if (
                message.role === "assistant" &&
                window.UnseenMarkdown
            ) {
                text.classList.add("formatted-message");
                window.UnseenMarkdown.render(text, message.content);
            } else {
                text.textContent = message.content;
            }

            bubble.append(name, text);
            element.append(avatar, bubble);
            messages.appendChild(element);
        });

        const content = document.getElementById("chat-content");
        content.scrollTop = content.scrollHeight;
    }

    newChat.addEventListener("click", async () => {
        if (isProcessing) return;

        setProcessing(true);

        try {
            await store.create();
        } catch (error) {
            showChatError(error.message);
            return;
        } finally {
            setProcessing(false);
        }

        renderHistory();
        renderConversation();

        if (mobile.matches) {
            setSidebar(true);
        }
    });

    setSidebar(mobile.matches);

    toggle.addEventListener("click", () => {
        setSidebar(!layout.classList.contains("sidebar-hidden"));
    });

    mobile.addEventListener("change", event => {
        setSidebar(event.matches);
    });

    document.addEventListener("keydown", event => {
        if (event.key === "Escape" && mobile.matches) {
            setSidebar(true);
            toggle.focus();
        }
    });

    document.addEventListener("click", event => {
        if (
            mobile.matches &&
            !layout.classList.contains("sidebar-hidden") &&
            !sidebar.contains(event.target) &&
            !toggle.contains(event.target)
        ) {
            setSidebar(true);
        }
    });


    // Interactive conversation starters

    document.querySelectorAll(".starter-card").forEach(card => {
        card.addEventListener("click", () => {
            const prompt = card.querySelector("strong").textContent.trim();

            sendMessage(prompt);
        });
    });


    // Manual message input

    const form = document.getElementById("message-form");
    const input = document.getElementById("message-input");
    const sendButton = document.getElementById("send-button");

    function updateSendButton() {
        sendButton.disabled = isProcessing || !input.value.trim();
    }

    let isProcessing = false;

    function setProcessing(value) {
        isProcessing = value;

        input.disabled = value;
        newChat.disabled = value;

        document.querySelectorAll(
            ".starter-card, .history-select, .history-delete"
        ).forEach(button => {
            button.disabled = value;
        });

        document.body.classList.toggle(
            "ai-thinking", value
        );

        updateSendButton();
    }

    function showChatError(message) {
        const error = document.createElement("div");

        error.className = "chat-error";
        error.setAttribute("role", "alert");
        error.textContent = message;

        messages.appendChild(error);

        const content = document.getElementById("chat-content");
        content.scrollTop = content.scrollHeight;
    }

    async function sendMessage(content) {
        const message = content.trim();

        if (!message || isProcessing) {
            return;
        }

        if (message.length > 4000) {
            showChatError("Maximum message length is 4000 characters.");
            return;
        }

        const externalAI =
            document.body.dataset.externalAi === "true";

        const activeConversation = store.getActive();
        const approvedId = typeof activeConversation === "string"
            ? activeConversation
            : activeConversation?.id;

        let externalConsent = false;

        if (externalAI) {
            externalConsent = Boolean(
                approvedId && approvedConversations.has(approvedId)
            );

            if (!externalConsent) {
                externalConsent = window.confirm(
                    "For this conversation, your messages and recent " +
                    "conversation history will be sent to Google Gemini " +
                    "to generate responses. Avoid sharing passwords or " +
                    "sensitive personal information. " +
                    "Do you agree to continue?"
                );
            }

            if (!externalConsent) {
                showChatError(
                    "Message not sent. External AI permission was declined."
                );
                return;
            }
        }

        setProcessing(true);

        const controller = new AbortController();

        const timeout = setTimeout(() => {
            controller.abort();
        }, 30000);

        let conversationId = null;

        try {
            if (!store.getActive()) {
                await store.create();
            }

            const conversation = store.getActive();
            conversationId = conversation.id;

            store.addMessage("user", message);

            input.value = "";

            renderHistory();
            renderConversation();
            setProcessing(true);
            showTypingIndicator();

            const response = await fetch("/api/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    conversation_id: conversationId,
                    message: message,
                    history: [],
                    external_ai_consent: externalConsent
                }),
                signal: controller.signal
            });

            const result = await response.json();

            if (response.ok && result.success && externalAI && externalConsent) {
                approvedConversations.add(conversationId);
            }


            if (!response.ok || !result.success) {
                throw new Error(
                    result.error?.message ||
                    "Unable to generate a response."
                );
            }

            if (
                typeof result.data?.reply !== "string" ||
                !result.data.reply.trim()
            ) {
                throw new Error("Invalid AI response.");
            }

            if (store.getActive()?.id !== conversationId) {
                throw new Error("Conversation changed.");
            }

            store.addMessage(
                "assistant",
                result.data.reply
            );

            await store.refresh();
            await store.select(conversationId);

            renderHistory();
            renderConversation();

        } catch (error) {
            hideTypingIndicator();

            if (conversationId) {
                try {
                    await store.refresh();
                    await store.select(conversationId);
                    renderHistory();
                    renderConversation();
                } catch {
                    // Preserve the current view if recovery fails.
                }
            }

            showChatError(
                error.name === "AbortError"
                    ? "Response timed out. Check your conversation before retrying."
                    : "Unable to complete the request. Please check your conversation."
            );

            console.error("Chat request failed:", error);

        } finally {
            clearTimeout(timeout);
            hideTypingIndicator();
            setProcessing(false);
            input.focus();
        }
    }

    form.addEventListener("submit", event => {
        event.preventDefault();
        sendMessage(input.value);
    });

    input.addEventListener("input", updateSendButton);

    input.addEventListener("keydown", event => {
        if (
            event.key === "Enter" &&
            !event.shiftKey &&
            !event.isComposing
        ) {
            event.preventDefault();
            sendMessage(input.value);
        }
    });

    updateSendButton();

    // Reusable typing indicator

    function showTypingIndicator() {
        hideTypingIndicator();

        const indicator = document.createElement("div");
        indicator.id = "typing-indicator";
        indicator.className = "typing-indicator";
        indicator.setAttribute("role", "status");
        indicator.setAttribute("aria-label", "AI is typing");

        for (let i = 0; i < 3; i++) {
            indicator.appendChild(document.createElement("span"));
        }

        messages.appendChild(indicator);

        const content = document.getElementById("chat-content");
        content.scrollTop = content.scrollHeight;
    }

    function hideTypingIndicator() {
        document.getElementById("typing-indicator")?.remove();
    }

    window.UnseenChatUI = {
        renderHistory,
        renderConversation,
        showTypingIndicator,
        hideTypingIndicator
    };

    setProcessing(true);

    try {
        await store.initialize();

        renderHistory();
        renderConversation();

        console.info("UNSEEN AI conversation management initialized.");
    } catch (error) {
        showChatError("Unable to load saved conversations. Refresh to retry.");
        console.error(error);
        return;
    } finally {
        setProcessing(false);
    }
});
