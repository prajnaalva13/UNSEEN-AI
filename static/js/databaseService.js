"use strict";

window.UnseenDatabase = (() => {

    async function request(path, options = {}) {
        const response = await fetch(path, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers
            },
            cache: "no-store"
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(
                result.error?.message || "Database request failed."
            );
        }

        return result.data;
    }

    function list() {
        return request("/api/conversations");
    }

    function create() {
        return request("/api/conversations", {
            method: "POST",
            body: JSON.stringify({})
        });
    }

    function get(id) {
        return request(
            `/api/conversations/${encodeURIComponent(id)}`
        );
    }

    function remove(id) {
        return request(
            `/api/conversations/${encodeURIComponent(id)}`,
            { method: "DELETE" }
        );
    }

    return {
        list,
        create,
        get,
        remove
    };
})();
