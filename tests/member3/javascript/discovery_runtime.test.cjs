// LOCAL_DISCOVERY_TESTS
"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const { randomUUID } = require("node:crypto");

const A = randomUUID();
const B = randomUUID();
const REVISION = randomUUID();

function deferred() {

    let resolve;
    let reject;

    const promise = new Promise((yes, no) => {
        resolve = yes;
        reject = no;
    });

    return { promise, resolve, reject };
}

function snapshot(id, completed = []) {

    return {
        conversation_id: id,
        revision: REVISION,
        completed_tasks: completed,
        result: {
            is_personalized: false,
            hidden_strengths: [
                { title: "Example strength" }
            ],
            interests: ["Technology"],
            opportunities: [],
            unexpected_connections: [],
            action_roadmap: [
                {
                    id: "stage-one",
                    stage: "Explore",
                    title: "Explore an opportunity",
                    description: "Example stage",
                    tasks: ["Task one", "Task two"]
                }
            ]
        }
    };
}

function createEnvironment() {

    const listeners = new Map();
    const elements = new Map();

    function eventTarget() {

        const handlers = new Map();

        return {
            disabled: false,
            checked: false,
            textContent: "",
            value: 0,
            max: 100,
            dataset: {},

            addEventListener(name, handler) {

                if (!handlers.has(name)) {
                    handlers.set(name, []);
                }

                handlers.get(name).push(handler);
            },

            async emit(name, event = {}) {

                for (const handler of handlers.get(name) || []) {
                    await handler(event);
                }
            },

            querySelectorAll() {
                return [];
            }
        };
    }

    const ids = [
        "load-discovery-preview",
        "discovery-preview-status",
        "roadmap-results",
        "reset-roadmap-progress",
        "roadmap-save-status",
        "roadmap-progress",
        "roadmap-progress-label"
    ];

    for (const id of ids) {
        elements.set(id, eventTarget());
    }

    const document = {

        getElementById(id) {
            return elements.get(id) || null;
        },

        addEventListener(name, handler) {

            if (!listeners.has(name)) {
                listeners.set(name, []);
            }

            listeners.get(name).push(handler);
        },

        dispatchEvent(event) {

            for (const handler of listeners.get(event.type) || []) {
                handler(event);
            }

            return true;
        }
    };

    const rendered = {
        strengths: [],
        interests: [],
        opportunities: [],
        connections: [],
        roadmap: []
    };

    const window = {

        confirm: () => true,

        UnseenDiscoveryNavigation: {

            validConversationId(value) {

                return typeof value === "string" &&
                    /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/.test(value);
            }
        },

        UnseenDiscoverySelection: {
            getSelectedId: () => null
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

    class CustomEvent {

        constructor(type, options = {}) {

            this.type = type;
            this.detail = options.detail;
        }
    }

    const context = vm.createContext({
        window,
        document,
        CustomEvent,
        AbortController,
        setTimeout,
        clearTimeout,
        console,
        fetch: async () => {
            throw new Error("Unexpected network request");
        }
    });

    function load(filename) {

        const source = fs.readFileSync(
            "static/js/" + filename,
            "utf8"
        );

        vm.runInContext(source, context, {
            filename
        });
    }

    function initialize() {

        document.dispatchEvent({
            type: "DOMContentLoaded"
        });
    }

    return {
        window,
        document,
        context,
        elements,
        rendered,
        load,
        initialize
    };
}

function controllerEnvironment(api) {

    const env = createEnvironment();

    env.window.UnseenDiscoveryAPI = api;

    env.load("persistentDiscoveries.js");

    env.load("persistentRoadmap.js");

    env.initialize();

    return env;
}

function response(status, data, code = null) {

    return {
        ok: status >= 200 && status < 300,
        status,

        async json() {

            return {
                success: status >= 200 && status < 300,
                data,
                error: code
                    ? { code, message: code }
                    : null
            };
        }
    };
}

function httpError(status) {

    return Object.assign(
        new Error("Request failed"),
        { status }
    );
}

test("API retrieves saved discoveries", async () => {

    const env = createEnvironment();

    env.context.fetch = async (url, options) => {

        assert.equal(url, "/api/discoveries/" + A);
        assert.equal(options.cache, "no-store");
        assert.equal(options.credentials, "same-origin");

        return response(200, snapshot(A));
    };

    env.load("discoveryAPI.js");

    const result =
        await env.window.UnseenDiscoveryAPI.get(A);

    assert.equal(result.conversation_id, A);
});

test("API rejects invalid conversation identifiers", async () => {

    const env = createEnvironment();

    env.load("discoveryAPI.js");

    await assert.rejects(
        env.window.UnseenDiscoveryAPI.get("../invalid"),
        /Invalid conversation identifier/
    );
});

test("API preserves HTTP error status", async () => {

    const env = createEnvironment();

    env.context.fetch = async () =>
        response(404, null, "NOT_FOUND");

    env.load("discoveryAPI.js");

    await assert.rejects(
        env.window.UnseenDiscoveryAPI.get(A),
        error => error.status === 404
    );
});

test("API creates preview with explicit POST", async () => {

    const env = createEnvironment();

    env.context.fetch = async (url, options) => {

        assert.equal(
            url,
            "/api/discoveries/" + A + "/preview"
        );

        assert.equal(options.method, "POST");
        assert.equal(options.body, "{}");

        return response(201, snapshot(A));
    };

    env.load("discoveryAPI.js");

    await env.window.UnseenDiscoveryAPI.createPreview(A);
});

test("API sends correct roadmap PATCH payload", async () => {

    const env = createEnvironment();

    const payload = {
        revision: REVISION,
        stage_id: "stage-one",
        task_index: 0,
        completed: true
    };

    env.context.fetch = async (url, options) => {

        assert.equal(
            url,
            "/api/discoveries/" + A + "/progress"
        );

        assert.equal(options.method, "PATCH");

        assert.deepEqual(
            JSON.parse(options.body),
            payload
        );

        return response(200, snapshot(A));
    };

    env.load("discoveryAPI.js");

    await env.window.UnseenDiscoveryAPI.updateProgress(
        A,
        payload
    );
});

test("API sends revision when resetting progress", async () => {

    const env = createEnvironment();

    env.context.fetch = async (url, options) => {

        assert.equal(
            url,
            "/api/discoveries/" + A + "/progress/reset"
        );

        assert.equal(options.method, "POST");

        assert.equal(
            JSON.parse(options.body).revision,
            REVISION
        );

        return response(200, snapshot(A));
    };

    env.load("discoveryAPI.js");

    await env.window.UnseenDiscoveryAPI.resetProgress(
        A,
        REVISION
    );
});

test("API propagates network failures", async () => {

    const env = createEnvironment();

    env.context.fetch = async () => {
        throw new Error("Network unavailable");
    };

    env.load("discoveryAPI.js");

    await assert.rejects(
        env.window.UnseenDiscoveryAPI.get(A),
        /Network unavailable/
    );
});

test("dashboard renders saved discovery collections", async () => {

    const env = controllerEnvironment({
        get: async id => snapshot(id)
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    assert.equal(
        controller.getSnapshot().conversation_id,
        A
    );

    assert.equal(env.rendered.strengths.length, 1);
    assert.equal(env.rendered.interests[0], "Technology");
    assert.equal(env.rendered.roadmap.length, 1);
});

test("dashboard clearly labels example discoveries", async () => {

    const env = controllerEnvironment({
        get: async id => snapshot(id)
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    assert.match(
        env.elements.get("discovery-preview-status").textContent,
        /not personalized results/
    );
});

test("missing discoveries enable explicit local generation", async () => {

    let creations = 0;

    const env = controllerEnvironment({

        get: async () => {
            throw httpError(404);
        },

        generateLocal: async id => {
            creations++;
            return snapshot(id);
        }
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    assert.equal(creations, 0);

    assert.equal(
        env.elements.get("load-discovery-preview").disabled,
        false
    );

    await controller.savePreview();

    assert.equal(creations, 1);
});

test("duplicate local generation clicks do not duplicate requests", async () => {

    let creations = 0;

    const pending = deferred();

    const env = controllerEnvironment({

        get: async () => {
            throw httpError(404);
        },

        generateLocal: async () => {
            creations++;
            return pending.promise;
        }
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    const first = controller.savePreview();

    await controller.savePreview();

    assert.equal(creations, 1);

    pending.resolve(snapshot(A));

    await first;
});

test("dashboard ignores outdated conversation responses", async () => {

    const pending = deferred();

    const env = controllerEnvironment({

        get: async id => {

            if (id === A) {
                return pending.promise;
            }

            return snapshot(B);
        }
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    const first = controller.loadConversation(A);

    await controller.loadConversation(B);

    pending.resolve(snapshot(A));

    await first;

    assert.equal(
        controller.getSnapshot().conversation_id,
        B
    );
});

test("switching conversations clears old discovery results", async () => {

    const pending = deferred();

    const env = controllerEnvironment({

        get: async id => id === A
            ? snapshot(A)
            : pending.promise
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    const switching = controller.loadConversation(B);

    assert.equal(env.rendered.strengths.length, 0);
    assert.equal(env.rendered.roadmap.length, 0);
    assert.equal(controller.getSnapshot(), null);

    pending.resolve(snapshot(B));

    await switching;
});

test("dashboard handles failed retrieval safely", async () => {

    const env = controllerEnvironment({

        get: async () => {
            throw new Error("Offline");
        }
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    assert.equal(
        env.window.UnseenPersistentDiscoveries.getSnapshot(),
        null
    );

    assert.equal(
        env.elements.get("load-discovery-preview").disabled,
        true
    );

    assert.match(
        env.elements.get("discovery-preview-status").textContent,
        /Unable to load/
    );
});

test("duplicate local generation conflict reloads existing discovery", async () => {

    let requests = 0;

    const env = controllerEnvironment({

        get: async id => {

            requests++;

            if (requests === 1) {
                throw httpError(404);
            }

            return snapshot(id);
        },

        generateLocal: async () => {
            throw httpError(409);
        }
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    await controller.savePreview();

    assert.equal(requests, 2);

    assert.equal(
        controller.getSnapshot().conversation_id,
        A
    );
});

test("roadmap restores saved progress percentage", async () => {

    const env = controllerEnvironment({

        get: async id => snapshot(id, [
            {
                stage_id: "stage-one",
                task_index: 0
            }
        ])
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    assert.equal(
        env.elements.get("roadmap-progress").value,
        50
    );
});

test("roadmap saves completion and updates progress", async () => {

    const env = controllerEnvironment({

        get: async id => snapshot(id),

        updateProgress: async (id, payload) => {

            assert.equal(payload.revision, REVISION);
            assert.equal(payload.completed, true);

            return snapshot(id, [
                {
                    stage_id: payload.stage_id,
                    task_index: payload.task_index
                }
            ]);
        }
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    await env.window.UnseenPersistentRoadmap
        .persistTask("stage-one", 0, true);

    assert.equal(
        env.elements.get("roadmap-progress").value,
        50
    );
});

test("roadmap prevents overlapping task updates", async () => {

    let writes = 0;

    const pending = deferred();

    const env = controllerEnvironment({

        get: async id => snapshot(id),

        updateProgress: async () => {
            writes++;
            return pending.promise;
        }
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    const roadmap = env.window.UnseenPersistentRoadmap;

    const first =
        roadmap.persistTask("stage-one", 0, true);

    await roadmap.persistTask("stage-one", 1, true);

    assert.equal(writes, 1);

    pending.resolve(snapshot(A));

    await first;
});

test("roadmap reloads stored state after failed save", async () => {

    let reads = 0;

    const env = controllerEnvironment({

        get: async id => {
            reads++;
            return snapshot(id);
        },

        updateProgress: async () => {
            throw new Error("Save failed");
        }
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    await env.window.UnseenPersistentRoadmap
        .persistTask("stage-one", 0, true);

    assert.equal(reads, 2);

    assert.equal(
        env.elements.get("roadmap-progress").value,
        0
    );
});

test("roadmap reset requires confirmation", async () => {

    let resets = 0;

    const env = controllerEnvironment({

        get: async id => snapshot(id),

        resetProgress: async id => {
            resets++;
            return snapshot(id);
        }
    });

    env.window.confirm = () => false;

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    await env.window.UnseenPersistentRoadmap
        .resetProgress();

    assert.equal(resets, 0);
});

test("roadmap reset restores zero progress", async () => {

    const env = controllerEnvironment({

        get: async id => snapshot(id, [
            {
                stage_id: "stage-one",
                task_index: 0
            }
        ]),

        resetProgress: async id => snapshot(id)
    });

    await env.window.UnseenPersistentDiscoveries
        .loadConversation(A);

    await env.window.UnseenPersistentRoadmap
        .resetProgress();

    assert.equal(
        env.elements.get("roadmap-progress").value,
        0
    );
});

test("old roadmap update cannot replace another conversation", async () => {

    const pending = deferred();

    const env = controllerEnvironment({

        get: async id => snapshot(id),

        updateProgress: async () => pending.promise
    });

    const controller =
        env.window.UnseenPersistentDiscoveries;

    await controller.loadConversation(A);

    const saving =
        env.window.UnseenPersistentRoadmap
            .persistTask("stage-one", 0, true);

    await controller.loadConversation(B);

    pending.resolve(snapshot(A, [
        {
            stage_id: "stage-one",
            task_index: 0
        }
    ]));

    await saving;

    assert.equal(
        controller.getSnapshot().conversation_id,
        B
    );

    assert.equal(
        env.elements.get("roadmap-progress").value,
        0
    );
});
