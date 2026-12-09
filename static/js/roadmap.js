window.UnseenRoadmap = (() => {

    let roadmap = [];
    let completed = new Set();

    function element(tag, className, content) {

        const node = document.createElement(tag);

        if (className) {
            node.className = className;
        }

        if (typeof content === "string") {
            node.textContent = content;
        }

        return node;
    }

    function validStage(item) {

        return item &&
            typeof item.id === "string" &&
            item.id.trim() &&
            typeof item.stage === "string" &&
            typeof item.title === "string" &&
            typeof item.description === "string" &&
            Array.isArray(item.tasks) &&
            item.tasks.length > 0 &&
            item.tasks.every(task =>
                typeof task === "string" &&
                task.trim()
            );
    }

    function taskKey(stage, index) {

        return JSON.stringify([stage.id, index]);
    }

    function totalTasks() {

        return roadmap.reduce(
            (total, stage) => total + stage.tasks.length,
            0
        );
    }

    function updateProgress() {

        const total = totalTasks();

        const count = completed.size;

        const percentage = total
            ? Math.round((count / total) * 100)
            : 0;

        const progress = document.getElementById(
            "roadmap-progress"
        );

        const label = document.getElementById(
            "roadmap-progress-label"
        );

        if (progress) {

            progress.value = percentage;
        }

        if (label) {

            label.textContent =
                count + " of " + total +
                " tasks completed (" +
                percentage + "%)";
        }
    }

    function createTask(stage, task, index) {

        const key = taskKey(stage, index);

        const label = element(
            "label",
            "roadmap-task"
        );

        const checkbox = document.createElement("input");

        checkbox.type = "checkbox";
        checkbox.dataset.stageId = stage.id;
        checkbox.dataset.taskIndex = String(index);

        checkbox.checked = completed.has(key);

        const text = element(
            "span",
            "roadmap-task-text",
            task
        );

        label.classList.toggle(
            "completed",
            checkbox.checked
        );

        checkbox.addEventListener("change", () => {
            if (window.UnseenPersistentRoadmap) return;

            if (checkbox.checked) {

                completed.add(key);

            } else {

                completed.delete(key);
            }

            label.classList.toggle(
                "completed",
                checkbox.checked
            );

            updateProgress();
        });

        label.appendChild(checkbox);

        label.appendChild(text);

        return label;
    }

    function createStage(stage, index) {

        const card = element(
            "article",
            "roadmap-stage"
        );

        const header = element(
            "div",
            "roadmap-stage-header"
        );

        header.appendChild(element(
            "span",
            "roadmap-stage-number",
            String(index + 1).padStart(2, "0")
        ));

        const heading = element(
            "div",
            "roadmap-stage-heading"
        );

        heading.appendChild(element(
            "span",
            "roadmap-stage-label",
            stage.stage
        ));

        heading.appendChild(element(
            "h3",
            "roadmap-stage-title",
            stage.title
        ));

        header.appendChild(heading);

        if (typeof stage.duration === "string") {

            header.appendChild(element(
                "span",
                "roadmap-duration",
                stage.duration
            ));
        }

        card.appendChild(header);

        card.appendChild(element(
            "p",
            "roadmap-stage-description",
            stage.description
        ));

        const tasks = element(
            "div",
            "roadmap-task-list"
        );

        stage.tasks.forEach((task, taskIndex) => {

            tasks.appendChild(
                createTask(stage, task, taskIndex)
            );
        });

        card.appendChild(tasks);

        return card;
    }

    function render() {

        const container = document.getElementById(
            "roadmap-results"
        );

        const controls = document.getElementById(
            "roadmap-controls"
        );

        if (!container) return;

        container.replaceChildren();

        if (controls) {

            controls.hidden = !roadmap.length;
        }

        if (!roadmap.length) {

            container.appendChild(element(
                "div",
                "discovery-empty",
                "Your personalized roadmap will appear here."
            ));

            updateProgress();

            return;
        }

        roadmap.forEach((stage, index) => {

            container.appendChild(
                createStage(stage, index)
            );
        });

        updateProgress();
    }

    function setRoadmap(items) {

        const seen = new Set();

        roadmap = Array.isArray(items)
            ? items.filter(item => {

                if (!validStage(item)) return false;

                if (seen.has(item.id)) return false;

                seen.add(item.id);

                return true;
            })
            : [];

        completed.clear();

        render();
    }

    function resetProgress() {

        completed.clear();

        render();
    }

    document.addEventListener("DOMContentLoaded", () => {
    if (window.UnseenPersistentRoadmap) return;


        const reset = document.getElementById(
            "reset-roadmap-progress"
        );

        if (reset) {

            reset.addEventListener(
                "click",
                resetProgress
            );
        }
    });

    return {
        setRoadmap,
        resetProgress
    };

})();
