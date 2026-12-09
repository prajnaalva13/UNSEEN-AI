"use strict";

window.UnseenDiscoveryAPI = (() => {

    async function request(
        conversationId,
        suffix = "",
        options = {}
    ) {

        if (
            !window.UnseenDiscoveryNavigation
                .validConversationId(conversationId)
        ) {
            throw new Error("Invalid conversation identifier.");
        }

        const controller = new AbortController();

        const timeout = setTimeout(
            () => controller.abort(),
            15000
        );

        try {

            const response = await fetch(
                "/api/discoveries/" +
                encodeURIComponent(conversationId) +
                suffix,
                {
                    ...options,
                    credentials: "same-origin",
                    cache: "no-store",
                    signal: controller.signal,
                    headers: {
                        "Accept": "application/json",
                        ...(options.headers || {}),
                    },
                }
            );

            const result = await response.json();

            if (!response.ok || result.success !== true) {

                const error = new Error(
                    result.error?.message ||
                    "Discovery request failed."
                );

                error.status = response.status;
                error.code = result.error?.code;

                throw error;
            }

            return result.data;

        } finally {

            clearTimeout(timeout);
        }
    }

    function get(conversationId) {

        return request(conversationId);
    }

    function createPreview(conversationId) {

        return request(
            conversationId,
            "/preview",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({}),
            }
        );
    }

    function updateProgress(conversationId, payload) {

        return request(
            conversationId,
            "/progress",
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify(payload),
            }
        );
    }

    function resetProgress(conversationId, revision) {

        return request(
            conversationId,
            "/progress/reset",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ revision }),
            }
        );
    }

    return {
        get,
        createPreview,
        updateProgress,
        resetProgress,
    };

})();


// Personalized generation support
(() => {
    const api = window.UnseenDiscoveryAPI;

    if (!api || typeof api.get !== "function") {
        throw new Error("Discovery API is unavailable.");
    }

    window.UnseenDiscoveryAPI = {
        ...api,

        async generate(conversationId) {
            const pattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

            if (
                typeof conversationId !== "string" ||
                !pattern.test(conversationId)
            ) {
                throw new Error("Invalid conversation ID.");
            }

            const controller = new AbortController();

            const timeout = setTimeout(
                () => controller.abort(),
                60000
            );

            try {
                const response = await fetch(
                    `/api/discoveries/${encodeURIComponent(conversationId)}/generate`,
                    {
                        method: "POST",
                        credentials: "same-origin",
                        cache: "no-store",
                        signal: controller.signal,
                        headers: {
                            "Content-Type": "application/json",
                            "Accept": "application/json"
                        },
                        body: JSON.stringify({})
                    }
                );

                const result = await response.json();

                if (!response.ok || result.success !== true) {
                    const error = new Error(
                        result.error?.message ||
                        "Unable to generate discoveries."
                    );

                    error.status = response.status;
                    error.code = result.error?.code;

                    throw error;
                }

                return result.data;

            } finally {
                clearTimeout(timeout);
            }
        }
    };
})();


// LOCAL_DISCOVERY_API

window.UnseenDiscoveryAPI.generateLocal = async function (conversationId) {

    const pattern = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

    if (typeof conversationId !== "string" ||
        !pattern.test(conversationId)) {
        throw new Error("Invalid conversation ID.");
    }

    const controller = new AbortController();

    const timeout = setTimeout(
        () => controller.abort(),
        15000
    );

    try {

        const response = await fetch(
            "/api/discoveries/" +
            encodeURIComponent(conversationId) +
            "/generate-local",
            {
                method: "POST",
                credentials: "same-origin",
                cache: "no-store",
                signal: controller.signal,
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                body: JSON.stringify({})
            }
        );

        const result = await response.json();

        if (!response.ok || result.success !== true) {

            const error = new Error(
                result.error?.message ||
                "Unable to generate discoveries."
            );

            error.status = response.status;
            error.code = result.error?.code;

            throw error;
        }

        return result.data;

    } finally {
        clearTimeout(timeout);
    }
};
