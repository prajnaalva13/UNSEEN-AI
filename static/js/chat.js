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
    const consentKey = "unseen_ai_gemini_consent_v1";
    const approvedConversations = new Set();

    try {
        const saved = JSON.parse(
            sessionStorage.getItem(consentKey) || "[]"
        );

        if (Array.isArray(saved)) {
            saved.filter(id => typeof id === "string")
                .forEach(id => approvedConversations.add(id));
        }
    } catch (error) {
        // Continue with temporary memory if storage is unavailable.
    }

    function rememberConsent(id) {
        if (typeof id !== "string" || !id) return;

        approvedConversations.add(id);

        try {
            sessionStorage.setItem(
                consentKey,
                JSON.stringify([...approvedConversations])
            );
        } catch (error) {
            // Temporary memory remains available.
        }
    }

    function forgetConsent(id) {
        approvedConversations.delete(id);

        try {
            sessionStorage.setItem(
                consentKey,
                JSON.stringify([...approvedConversations])
            );
        } catch (error) {
            // Temporary memory has already been updated.
        }
    }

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
                    forgetConsent(conversation.id);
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


    function activeAdventure(history) {
        let active = false;

        for (const message of history) {
            if (message.role !== "user") continue;

            const text = message.content.trim().toLowerCase();

            if (/\b(no games|no scenarios|no adventures|no more games|no more scenarios|no more adventures|stop the game|stop the adventure|normal conversation only|just normal conversation|don't want scenarios|don't want games)\b/.test(text) ||
                /^(?:please\s+)?(?:stop|skip|just answer)\b/.test(text)) {
                active = false;
            } else if (
                /^start an adventure in (?:the )?(city of secrets|infinite library|lost space station|impossible laboratory|forest of choices|unwritten world)[.!?]*$/.test(text) ||
                /^(start an adventure|i want an adventure|resume adventures|let's play a game|play a game|imagine a scenario|give me a creative scenario)[.!?]*$/.test(text)
            ) {
                active = true;
            } else if (
                /^(what|why|how|when|where|who|can you|could you|explain|tell me|give me|help me)\b/.test(text) ||
                text.includes("?")
            ) {
                active = false;
            }
        }

        return active;
    }

    function renderConversation() {
        const conversation = store.getActive();

        messages.replaceChildren();

        if (!conversation || !conversation.messages.length) {
            welcome.hidden = false;
            return;
        }

        welcome.hidden = true;

        const worldAssets = {
            "city of secrets": "city",
            "infinite library": "library",
            "lost space station": "space",
            "impossible laboratory": "lab",
            "forest of choices": "forest",
            "unwritten world": "dream"
        };

        conversation.messages.forEach((message, index) => {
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

            bubble.append(name);

            const previous = conversation.messages[index - 1];

            const worldRequest = previous?.role === "user"
                ? previous.content.trim().toLowerCase().match(
                    /^start an adventure in (?:the )?(.+?)[.!?]*$/
                )
                : null;

            const world = worldRequest
                ? worldAssets[worldRequest[1]]
                : null;

            if (message.role === "assistant" &&
                world &&
                Object.values(worldAssets).includes(world)) {

                const image = document.createElement("img");
                image.className = "scenario-image";
                image.src = "/static/images/worlds/" + world + ".webp";
                image.alt = "Illustration of " + worldRequest[1];
                image.loading = "lazy";

                image.addEventListener("error", () => image.remove());

                bubble.appendChild(image);
            }

            bubble.appendChild(text);

            if (message.role === "assistant" &&
                activeAdventure(conversation.messages.slice(0, index)) &&
                index === conversation.messages.length - 1) {

                const choices = message.content
                    .split(/\r?\n/)
                    .map(line => line.match(
                        /^\s*([1-4])[.)]\s+(.{1,250})$/
                    ))
                    .filter(Boolean);

                const valid = choices.length >= 3 &&
                    choices.length <= 4 &&
                    choices.every((choice, i) =>
                        Number(choice[1]) === i + 1
                    );

                if (valid) {
                    const scenarioText = message.content
                        .split(/\r?\n/)
                        .filter(line => !/^\s*([1-4])[.)]\s+(.{1,250})$/.test(line))
                        .join("\n")
                        .trim();

                    if (window.UnseenMarkdown) {
                        window.UnseenMarkdown.render(text, scenarioText);
                    } else {
                        text.textContent = scenarioText;
                    }

                    const panel = document.createElement("div");
                    panel.className = "scenario-choices";

                    choices.forEach(choice => {
                        const button = document.createElement("button");
                        button.type = "button";
                        button.className = "scenario-choice";
                        button.textContent = choice[2];
                        button.disabled = isProcessing;

                        button.addEventListener("click", () => {
                            sendMessage(choice[2]);
                        });

                        panel.appendChild(button);
                    });

                    const skip = document.createElement("button");
                    skip.type = "button";
                    skip.className = "scenario-choice";
                    skip.textContent = "Skip this adventure";
                    skip.disabled = isProcessing;
                    skip.addEventListener("click", () => {
                        sendMessage("Skip this adventure");
                    });

                    panel.appendChild(skip);
                    bubble.appendChild(panel);
                }
            }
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


    // Optional creative exploration worlds
    document.querySelectorAll(".world-card").forEach(card => {
        card.addEventListener("click", () => {
            sendMessage(card.dataset.worldPrompt);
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
            ".starter-card, .world-card, .scenario-choice, .history-select, .history-delete"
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

            if (externalConsent && approvedId) {
                rememberConsent(approvedId);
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
                rememberConsent(conversationId);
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
