"use strict";

(function () {

    function appendInline(parent, value) {
        const pattern = /(\*\*[^*\n]+\*\*|\*[^*\n]+\*|`[^`\n]+`)/g;

        let position = 0;

        for (const match of value.matchAll(pattern)) {
            parent.appendChild(
                document.createTextNode(
                    value.slice(position, match.index)
                )
            );

            const token = match[0];

            let element;

            if (token.startsWith("**")) {
                element = document.createElement("strong");
                element.textContent = token.slice(2, -2);
            } else if (token.startsWith("*")) {
                element = document.createElement("em");
                element.textContent = token.slice(1, -1);
            } else {
                element = document.createElement("code");
                element.textContent = token.slice(1, -1);
            }

            parent.appendChild(element);

            position = match.index + token.length;
        }

        parent.appendChild(
            document.createTextNode(value.slice(position))
        );
    }

    function render(container, content) {
        container.replaceChildren();

        const lines = String(content ?? "")
            .replace(/\r\n?/g, "\n")
            .split("\n");

        let list = null;
        let listType = null;
        let codeBlock = null;

        function closeList() {
            list = null;
            listType = null;
        }

        for (const raw of lines) {
            const line = raw.trim();

            if (/^```/.test(line)) {
                closeList();

                if (codeBlock) {
                    codeBlock = null;
                } else {
                    const pre = document.createElement("pre");
                    codeBlock = document.createElement("code");
                    pre.appendChild(codeBlock);
                    container.appendChild(pre);
                }

                continue;
            }

            if (codeBlock) {
                codeBlock.textContent += raw + "\n";
                continue;
            }

            if (!line) {
                closeList();
                continue;
            }

            const heading = line.match(/^(#{1,6})\s+(.+)$/);

            if (heading) {
                closeList();

                const level = Math.min(
                    heading[1].length + 2, 6
                );

                const element = document.createElement(
                    "h" + level
                );

                appendInline(element, heading[2]);
                container.appendChild(element);

                continue;
            }

            if (/^(?:-{3,}|\*{3,}|_{3,})$/.test(line)) {
                closeList();
                container.appendChild(
                    document.createElement("hr")
                );
                continue;
            }

            const bullet = line.match(/^[-*+]\s+(.+)$/);
            const numbered = line.match(/^(\d+)[.)]\s+(.+)$/);

            if (bullet || numbered) {
                const type = numbered ? "ol" : "ul";

                if (!list || listType !== type) {
                    list = document.createElement(type);
                    listType = type;

                    if (numbered) {
                        list.start = Number(numbered[1]);
                    }

                    container.appendChild(list);
                }

                const item = document.createElement("li");

                appendInline(
                    item,
                    numbered ? numbered[2] : bullet[1]
                );

                list.appendChild(item);
                continue;
            }

            closeList();

            const paragraph = document.createElement("p");

            appendInline(paragraph, line);
            container.appendChild(paragraph);
        }
    }

    window.UnseenMarkdown = { render };

})();
