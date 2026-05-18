// src/static/js/chat.js

function appendMessage(text, isUser = false) {
    const chatBox = document.getElementById("chat-box");
    if (!chatBox) return;

    const msgDiv = document.createElement("div");
    if (isUser) {
        msgDiv.className = "bg-blue-900/40 border border-blue-700/50 rounded-lg p-3 max-w-[85%] ml-auto text-gray-100";
    } else {
        msgDiv.className = "bg-gray-800 border border-gray-700 rounded-lg p-3 max-w-[85%] text-gray-300 whitespace-pre-wrap";
    }

    msgDiv.textContent = text;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function sendChatMessage() {
    const inputEl = document.getElementById("user-input");
    if (!inputEl) return;

    const prompt = inputEl.value.trim();
    if (!prompt) return;

    appendMessage(prompt, true);
    inputEl.value = "";

    const csrfTokenEl = document.getElementById("csrf_token");
    const csrfToken = csrfTokenEl ? csrfTokenEl.value : "";

    const chatBox = document.getElementById("chat-box");
    const typingIndicator = document.createElement("div");
    typingIndicator.className = "text-xs text-gray-500 animate-pulse italic";
    typingIndicator.id = "typing-indicator";
    typingIndicator.textContent = "Routing query to responsible data agent...";
    chatBox.appendChild(typingIndicator);
    chatBox.scrollTop = chatBox.scrollHeight;

    fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": csrfToken
        },
        body: JSON.stringify({ message: prompt })
    })
    .then(response => {
        if (!response.ok) {
            throw new Error(`HTTP Error Status: ${response.status}`);
        }
        return response.json();
    })
    .then(data => {
        const indicator = document.getElementById("typing-indicator");
        if (indicator) indicator.remove();

        if (data.status === "success") {
            appendMessage(data.response, false);

            if (data.visuals && data.visuals.has_plot) {
                const statusEl = document.getElementById("render-status");
                if (statusEl) statusEl.textContent = "Status: Rendering requested plots...";

                if (data.visuals.target_container === "wafer") {
                    const container = document.getElementById("wafer-map-container");
                    if (container) container.innerHTML = data.visuals.div_html;
                } else if (data.visuals.target_container === "packaged") {
                    const container = document.getElementById("packaged-plot-container");
                    if (container) container.innerHTML = data.visuals.div_html;
                }

                // Force browser script context evaluation via fresh node insertion
                const scriptSandbox = document.getElementById("bokeh-script-sandbox");
                if (scriptSandbox) {
                    scriptSandbox.innerHTML = "";
                    const scriptEl = document.createElement("script");
                    scriptEl.type = "text/javascript";

                    // Decode structural layout tokens safely out of script elements
                    const parser = new DOMParser();
                    const parsedDoc = parser.parseFromString(data.visuals.script_js, "text/html");
                    const internalScript = parsedDoc.querySelector("script");

                    scriptEl.text = internalScript ? internalScript.textContent : data.visuals.script_js;
                    scriptSandbox.appendChild(scriptEl);
                }

                if (statusEl) statusEl.textContent = "Status: Plot mounted successfully";
            }
        } else {
            appendMessage("Error: " + (data.message || "Unknown error encountered."), false);
        }
    })
    .catch(err => {
        const indicator = document.getElementById("typing-indicator");
        if (indicator) indicator.remove();

        appendMessage("System communication failure: Unable to reach the local agent cluster.", false);
        console.error("Fetch Exception encountered: ", err);
    });
}
