// LOCAL_DISCOVERY_TESTS
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { randomUUID } = require("node:crypto");

const apiSource = fs.readFileSync(
    "static/js/discoveryAPI.js", "utf8"
);

const dashboardSource = fs.readFileSync(
    "static/js/persistentDiscoveries.js", "utf8"
);

function httpError(status, code) {
    return Object.assign(
        new Error(code || "Request failed"),
        { status, code }
    );
}

function savedResult(id, personalized = true) {
    return {
        conversation_id: id,
        revision: randomUUID(),
        completed_tasks: [],
        result: {
            is_personalized: personalized,
            hidden_strengths: [{ title: "Creative Thinking" }],
            interests: ["Technology"],
            opportunities: [{ title: "AI Project" }],
            unexpected_connections: [{ title: "Art and Technology" }],
            action_roadmap: [{ title: "Explore" }]
        }
    };
}

function setup(mode = "live") {
    const id = randomUUID();
    const calls = [];
    const events = [];
    const rendered = {};

    const button = {
        disabled: false,
        textContent: "",
        addEventListener() {}
    };

    const status = { textContent: "" };

    const elements = {
        "load-discovery-preview": button,
        "discovery-preview-status": status,
        "discovery-app-mode": { textContent: mode }
    };

    const window = {
        confirm: () => true,

        UnseenDiscoveryNavigation: {
            validConversationId: value =>
                typeof value === "string" &&
                /^[0-9a-f-]{36}$/.test(value)
        },

        UnseenDiscoverySelection: {
            getSelectedId: () => null
        },

        UnseenDiscoveryAPI: {
            async get() {
                throw httpError(404);
            },

            async generate(cid) {
                calls.push(["generate", cid]);
                return savedResult(cid);
            },

            async createPreview(cid) {
                calls.push(["preview", cid]);
                return savedResult(cid, false);
            },

            async generateLocal(cid) {
                calls.push(["local", cid]);

                const value = savedResult(cid, true);

                value.result.mode = "local_rule_based";

                return value;
            }
        },

        UnseenDiscoveries: {
            renderStrengths(value) {
                rendered.strengths = value;
            },
            renderInterests(value) {
                rendered.interests = value;
            }
        },

        UnseenOpportunities: {
            setOpportunities(value) {
                rendered.opportunities = value;
            }
        },

        UnseenConnections: {
            renderConnections(value) {
                rendered.connections = value;
            }
        },

        UnseenRoadmap: {
            setRoadmap(value) {
                rendered.roadmap = value;
            }
        }
    };

    const document = {
        getElementById: name => elements[name] || null,
        addEventListener() {},
        dispatchEvent(event) {
            events.push(event);
        }
    };

    class CustomEvent {
        constructor(type, options) {
            this.type = type;
            this.detail = options.detail;
        }
    }

    vm.runInNewContext(dashboardSource, {
        window,
        document,
        CustomEvent,
        console
    });

    return {
        id,
        window,
        button,
        status,
        calls,
        events,
        rendered,
        dashboard: window.UnseenPersistentDiscoveries
    };
}

test("live mode enables personalized generation", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);

    assert.equal(env.button.disabled, false);
    assert.equal(
        env.button.textContent,
        "Generate personalized discoveries"
    );
});

test("mock mode generates personalized local discoveries", async () => {
    const env = setup("mock");

    await env.dashboard.loadConversation(env.id);

    assert.equal(
        env.button.textContent,
        "Generate local discoveries"
    );

    await env.dashboard.savePreview();

    assert.equal(env.calls.length, 1);
    assert.equal(env.calls[0][0], "local");
    assert.equal(env.calls[0][1], env.id);

    assert.equal(
        env.dashboard.getSnapshot().result.is_personalized,
        true
    );

    assert.equal(
        env.dashboard.getSnapshot().result.mode,
        "local_rule_based"
    );
});

test("live generation uses personalized endpoint", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.calls.length, 1);
    assert.equal(env.calls[0][0], "generate");
    assert.equal(env.calls[0][1], env.id);
    assert.equal(
        env.dashboard.getSnapshot().result.is_personalized,
        true
    );
});

test("privacy cancellation prevents generation", async () => {
    const env = setup();

    env.window.confirm = () => false;

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.calls.length, 0);
    assert.equal(env.dashboard.getSnapshot(), null);
    assert.equal(env.button.disabled, false);
});

test("privacy confirmation is requested in live mode", async () => {
    const env = setup();
    let notice = "";

    env.window.confirm = message => {
        notice = message;
        return true;
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.match(notice, /external AI provider/);
    assert.match(notice, /sensitive personal information/);
});

test("mock mode does not request external AI confirmation", async () => {
    const env = setup("mock");

    env.window.confirm = () => {
        throw new Error("Unexpected confirmation");
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.calls.length, 1);
});

test("duplicate generation clicks are prevented", async () => {
    const env = setup();
    let release;
    let count = 0;

    env.window.UnseenDiscoveryAPI.generate = cid => {
        count++;

        return new Promise(resolve => {
            release = () => resolve(savedResult(cid));
        });
    };

    await env.dashboard.loadConversation(env.id);

    const first = env.dashboard.savePreview();

    await env.dashboard.savePreview();

    assert.equal(count, 1);
    assert.equal(env.button.disabled, true);

    release();
    await first;
});

test("unavailable engine is handled safely", async () => {
    const env = setup();

    env.window.UnseenDiscoveryAPI.generate = async () => {
        throw httpError(503, "AI_UNAVAILABLE");
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.match(env.status.textContent, /unavailable/);
    assert.equal(env.button.disabled, true);
    assert.equal(env.dashboard.getSnapshot(), null);
});

test("execution failure permits another attempt", async () => {
    const env = setup();

    env.window.UnseenDiscoveryAPI.generate = async () => {
        throw httpError(502, "AI_EXECUTION_FAILED");
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.match(env.status.textContent, /Unable to generate/);
    assert.equal(env.button.disabled, false);
});

test("changed conversation permits regeneration", async () => {
    const env = setup();

    env.window.UnseenDiscoveryAPI.generate = async () => {
        throw httpError(409, "CONVERSATION_CHANGED");
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.match(env.status.textContent, /conversation changed/);
    assert.equal(env.button.disabled, false);
});

test("duplicate saved result conflict reloads discoveries", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);

    env.window.UnseenDiscoveryAPI.get = async cid =>
        savedResult(cid);

    env.window.UnseenDiscoveryAPI.generate = async () => {
        throw httpError(409, "DISCOVERY_EXISTS");
    };

    await env.dashboard.savePreview();

    assert.equal(
        env.dashboard.getSnapshot().conversation_id,
        env.id
    );
});

test("old generation cannot overwrite another conversation", async () => {
    const env = setup();
    const otherId = randomUUID();
    let release;

    env.window.UnseenDiscoveryAPI.generate = cid =>
        new Promise(resolve => {
            release = () => resolve(savedResult(cid));
        });

    await env.dashboard.loadConversation(env.id);

    const pending = env.dashboard.savePreview();

    await env.dashboard.loadConversation(otherId);

    release();
    await pending;

    assert.equal(env.dashboard.getSelectedId(), otherId);
    assert.equal(env.dashboard.getSnapshot(), null);
});

test("personalized results render all five sections", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.rendered.strengths.length, 1);
    assert.equal(env.rendered.interests.length, 1);
    assert.equal(env.rendered.opportunities.length, 1);
    assert.equal(env.rendered.connections.length, 1);
    assert.equal(env.rendered.roadmap.length, 1);
});

test("successful generation notifies roadmap controller", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(
        env.events[0].type,
        "unseen:discovery-loaded"
    );

    assert.equal(
        env.events[0].detail.snapshot.conversation_id,
        env.id
    );
});

test("saved discoveries cannot be generated twice", async () => {
    const env = setup();

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();
    await env.dashboard.savePreview();

    assert.equal(env.calls.length, 1);
    assert.equal(env.button.disabled, true);
});

test("unknown application mode disables generation", async () => {
    const env = setup("unknown");

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.button.disabled, true);
    assert.equal(env.calls.length, 0);
});

function setupAPI(fetchImplementation) {
    const window = {};

    vm.runInNewContext(apiSource, {
        window,
        fetch: fetchImplementation,
        AbortController,
        setTimeout,
        clearTimeout,
        console
    });

    return window.UnseenDiscoveryAPI;
}

test("generation API sends correct POST request", async () => {
    const id = randomUUID();
    let request;

    const api = setupAPI(async (url, options) => {
        request = { url, options };

        return {
            ok: true,
            status: 201,
            json: async () => ({
                success: true,
                data: savedResult(id)
            })
        };
    });

    const result = await api.generate(id);

    assert.equal(
        request.url,
        `/api/discoveries/${id}/generate`
    );

    assert.equal(request.options.method, "POST");
    assert.equal(request.options.body, "{}");
    assert.equal(
        request.options.credentials,
        "same-origin"
    );
    assert.equal(result.conversation_id, id);
});

test("generation API rejects invalid identifiers", async () => {
    let count = 0;

    const api = setupAPI(async () => {
        count++;
    });

    await assert.rejects(
        api.generate("invalid-id"),
        /Invalid conversation ID/
    );

    assert.equal(count, 0);
});

test("generation API preserves backend error information", async () => {
    const api = setupAPI(async () => ({
        ok: false,
        status: 503,
        json: async () => ({
            success: false,
            error: {
                code: "AI_UNAVAILABLE",
                message: "Engine unavailable"
            }
        })
    }));

    await assert.rejects(
        api.generate(randomUUID()),
        error =>
            error.status === 503 &&
            error.code === "AI_UNAVAILABLE"
    );
});

test("generation API propagates network failures", async () => {
    const api = setupAPI(async () => {
        throw new Error("Network unavailable");
    });

    await assert.rejects(
        api.generate(randomUUID()),
        /Network unavailable/
    );
});


test("local discovery API sends correct POST request", async () => {
    const id = randomUUID();
    let request;

    const api = setupAPI(async (url, options) => {
        request = { url, options };

        return {
            ok: true,
            status: 201,
            json: async () => ({
                success: true,
                data: savedResult(id)
            })
        };
    });

    const result = await api.generateLocal(id);

    assert.equal(
        request.url,
        `/api/discoveries/${id}/generate-local`
    );

    assert.equal(request.options.method, "POST");
    assert.equal(request.options.body, "{}");
    assert.equal(request.options.credentials, "same-origin");
    assert.equal(request.options.cache, "no-store");
    assert.equal(result.conversation_id, id);
});

test("local discovery API rejects invalid identifiers", async () => {
    let count = 0;

    const api = setupAPI(async () => {
        count++;
    });

    await assert.rejects(
        api.generateLocal("invalid-id"),
        /Invalid conversation ID/
    );

    assert.equal(count, 0);
});

test("local discovery API preserves backend errors", async () => {
    const api = setupAPI(async () => ({
        ok: false,
        status: 400,
        json: async () => ({
            success: false,
            error: {
                code: "INSUFFICIENT_DISCOVERY_INPUT",
                message: "More information required"
            }
        })
    }));

    await assert.rejects(
        api.generateLocal(randomUUID()),
        error =>
            error.status === 400 &&
            error.code === "INSUFFICIENT_DISCOVERY_INPUT"
    );
});

test("local discovery API propagates network failures", async () => {
    const api = setupAPI(async () => {
        throw new Error("Network unavailable");
    });

    await assert.rejects(
        api.generateLocal(randomUUID()),
        /Network unavailable/
    );
});

test("local discoveries display accurate rule-based disclosure", async () => {
    const env = setup("mock");

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.match(env.status.textContent, /rule-based/);
    assert.match(env.status.textContent, /not Gemini-generated/);
    assert.doesNotMatch(
        env.status.textContent,
        /Saved AI-generated discoveries/
    );

    assert.equal(env.rendered.strengths.length, 1);
    assert.equal(env.rendered.interests.length, 1);
    assert.equal(env.rendered.opportunities.length, 1);
    assert.equal(env.rendered.connections.length, 1);
    assert.equal(env.rendered.roadmap.length, 1);
});

test("insufficient local discovery input permits retry", async () => {
    const env = setup("mock");

    env.window.UnseenDiscoveryAPI.generateLocal = async () => {
        throw httpError(
            400,
            "INSUFFICIENT_DISCOVERY_INPUT"
        );
    };

    await env.dashboard.loadConversation(env.id);
    await env.dashboard.savePreview();

    assert.equal(env.dashboard.getSnapshot(), null);
    assert.equal(env.button.disabled, false);
    assert.match(env.status.textContent, /Share more/);
});
