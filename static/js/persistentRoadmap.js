"use strict";

window.UnseenPersistentRoadmap = (() => {

    let snapshot = null;
    let generation = 0;
    let busy = false;

    function setStatus(message) {

        const status = document.getElementById(
            "roadmap-save-status"
        );

        if (status) {
            status.textContent = message;
        }
    }

    function getContainer() {

        return document.getElementById(
            "roadmap-results"
        );
    }

    function getResetButton() {

        return document.getElementById(
            "reset-roadmap-progress"
        );
    }

    function taskKey(stageId, taskIndex) {

        return JSON.stringify([
            stageId,
            taskIndex,
        ]);
    }

    function updateControls() {

        const container = getContainer();

        if (container) {

            container.querySelectorAll(
                'input[type="checkbox"]'
            ).forEach(control => {

                control.disabled =
                    busy || !snapshot;
            });
        }

        const reset = getResetButton();

        if (reset) {

            reset.disabled =
                busy || !snapshot;
        }
    }

    function renderProgress() {

        if (!snapshot) {

            updateControls();

            return;
        }

        const completed = new Set(
            snapshot.completed_tasks.map(task =>

                taskKey(
                    task.stage_id,
                    task.task_index
                )
            )
        );

        const stages =
            snapshot.result.action_roadmap;

        let total = 0;
        let count = 0;

        stages.forEach(stage => {

            stage.tasks.forEach((task, index) => {

                total += 1;

                if (
                    completed.has(
                        taskKey(stage.id, index)
                    )
                ) {

                    count += 1;
                }
            });
        });

        const container = getContainer();

        if (container) {

            container.querySelectorAll(
                'input[data-stage-id][data-task-index]'
            ).forEach(control => {

                const checked = completed.has(
                    taskKey(
                        control.dataset.stageId,
                        Number(control.dataset.taskIndex)
                    )
                );

                control.checked = checked;

                control.closest(".roadmap-task")
                    ?.classList.toggle(
                        "completed",
                        checked
                    );
            });
        }

        const percent = total
            ? Math.round(count / total * 100)
            : 0;

        const progress = document.getElementById(
            "roadmap-progress"
        );

        const label = document.getElementById(
            "roadmap-progress-label"
        );

        if (progress) {

            progress.max = 100;
            progress.value = percent;
        }

        if (label) {

            label.textContent =
                count + " of " + total +
                " tasks completed (" +
                percent + "%)";
        }

        updateControls();
    }

    function loadSnapshot(value) {

        generation += 1;

        snapshot = value || null;

        busy = false;

        renderProgress();

        setStatus(
            snapshot
                ? "Progress is saved to this conversation."
                : "Select a conversation with saved discoveries."
        );
    }

    function isCurrent(token, conversationId) {

        return (
            token === generation &&
            snapshot?.conversation_id === conversationId &&
            window.UnseenPersistentDiscoveries
                .getSelectedId() === conversationId
        );
    }

    async function persistTask(
        stageId,
        taskIndex,
        completed
    ) {

        if (!snapshot || busy) {

            renderProgress();

            return;
        }

        const id = snapshot.conversation_id;

        const token = generation;

        const payload = {
            revision: snapshot.revision,
            stage_id: stageId,
            task_index: taskIndex,
            completed,
        };

        busy = true;

        updateControls();

        setStatus("Saving task progress...");

        try {

            const result =
                await window.UnseenDiscoveryAPI
                    .updateProgress(id, payload);

            if (!isCurrent(token, id)) return;

            window.UnseenPersistentDiscoveries
                .renderSnapshot(result);

            setStatus("Task progress saved.");

        } catch (error) {

            if (!isCurrent(token, id)) return;

            await recoverProgress(id, token);

        } finally {

            if (isCurrent(token, id)) {

                busy = false;

                renderProgress();
            }
        }
    }

    async function recoverProgress(id, token) {

        try {

            const result =
                await window.UnseenDiscoveryAPI.get(id);

            if (!isCurrent(token, id)) return;

            window.UnseenPersistentDiscoveries
                .renderSnapshot(result);

            setStatus(
                "The save could not be confirmed. " +
                "Latest stored progress has been reloaded."
            );

        } catch (error) {

            if (!isCurrent(token, id)) return;

            renderProgress();

            snapshot = null;

            updateControls();

            setStatus(
                "Unable to verify saved progress. " +
                "Refresh the page before making further changes."
            );
        }
    }

    async function resetProgress() {

        if (!snapshot || busy) return;

        if (
            !window.confirm(
                "Reset all completed roadmap tasks " +
                "for this conversation?"
            )
        ) {
            return;
        }

        const id = snapshot.conversation_id;

        const token = generation;

        const revision = snapshot.revision;

        busy = true;

        updateControls();

        setStatus("Resetting saved progress...");

        try {

            const result =
                await window.UnseenDiscoveryAPI
                    .resetProgress(id, revision);

            if (!isCurrent(token, id)) return;

            window.UnseenPersistentDiscoveries
                .renderSnapshot(result);

            setStatus("Saved roadmap progress reset.");

        } catch (error) {

            if (!isCurrent(token, id)) return;

            await recoverProgress(id, token);

        } finally {

            if (isCurrent(token, id)) {

                busy = false;

                renderProgress();
            }
        }
    }

    function initialize() {

        const container = getContainer();

        if (!container) return;

        container.addEventListener(
            "change",
            event => {

                const control = event.target;

                if (
                    !control.matches(
                        'input[data-stage-id][data-task-index]'
                    )
                ) {
                    return;
                }

                persistTask(
                    control.dataset.stageId,
                    Number(control.dataset.taskIndex),
                    control.checked
                );
            }
        );

        const reset = getResetButton();

        if (reset) {

            reset.addEventListener(
                "click",
                resetProgress
            );
        }

        document.addEventListener(
            "unseen:conversation-selected",
            () => loadSnapshot(null)
        );

        document.addEventListener(
            "unseen:discovery-loaded",
            event => {

                loadSnapshot(
                    event.detail?.snapshot
                );
            }
        );

        loadSnapshot(
            window.UnseenPersistentDiscoveries
                .getSnapshot()
        );
    }

    return {
        initialize,
        loadSnapshot,
        persistTask,
        resetProgress,
    };

})();

document.addEventListener("DOMContentLoaded", () => {

    window.UnseenPersistentRoadmap.initialize();
});
