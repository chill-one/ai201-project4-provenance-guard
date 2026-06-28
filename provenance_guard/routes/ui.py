from flask import Blueprint

ui_bp = Blueprint("ui", __name__)


@ui_bp.get("/ui")
def ui():
    return UI_HTML


UI_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Provenance Guard</title>
  <style>
    :root {
      color-scheme: light;
      --bg: #f8fafc;
      --panel: #ffffff;
      --border: #d8dee9;
      --text: #172033;
      --muted: #5b6475;
      --accent: #2563eb;
      --accent-strong: #1d4ed8;
      --error: #b91c1c;
      --success: #047857;
    }
    * {
      box-sizing: border-box;
    }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: Arial, sans-serif;
      margin: 0;
    }
    header {
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      padding: 18px 24px;
    }
    main {
      display: grid;
      gap: 18px;
      grid-template-columns: minmax(0, 1fr) minmax(320px, 0.85fr);
      margin: 0 auto;
      max-width: 1180px;
      padding: 24px;
    }
    h1, h2, h3 {
      margin: 0;
    }
    h1 {
      font-size: 26px;
    }
    h2 {
      font-size: 18px;
      margin-bottom: 14px;
    }
    h3 {
      font-size: 15px;
      margin-bottom: 8px;
    }
    nav {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 12px;
    }
    nav a {
      color: var(--accent);
      font-weight: 700;
      text-decoration: none;
    }
    nav a:hover {
      text-decoration: underline;
    }
    section {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 18px;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 6px;
    }
    input, textarea, button {
      font: inherit;
    }
    input[type="text"], input[type="file"], textarea {
      border: 1px solid var(--border);
      border-radius: 6px;
      color: var(--text);
      padding: 10px;
      width: 100%;
    }
    textarea {
      min-height: 180px;
      resize: vertical;
    }
    .grid {
      display: grid;
      gap: 14px;
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .field {
      margin-bottom: 14px;
    }
    .mode-switch {
      display: flex;
      gap: 8px;
      margin-bottom: 16px;
    }
    .mode-switch button, .primary, .secondary {
      border: 1px solid var(--border);
      border-radius: 6px;
      cursor: pointer;
      font-weight: 700;
      padding: 10px 12px;
    }
    .mode-switch button {
      background: #eef2ff;
      color: #1e3a8a;
    }
    .mode-switch button[aria-pressed="true"], .primary {
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
    }
    .primary:hover {
      background: var(--accent-strong);
    }
    .secondary {
      background: #ffffff;
      color: var(--accent);
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 12px;
    }
    .muted {
      color: var(--muted);
      font-size: 13px;
    }
    .status {
      border-radius: 6px;
      margin-top: 12px;
      padding: 10px;
    }
    .status.error {
      background: #fee2e2;
      color: var(--error);
    }
    .status.success {
      background: #d1fae5;
      color: var(--success);
    }
    .result-list {
      display: grid;
      gap: 10px;
      margin: 0;
    }
    .result-row {
      border-bottom: 1px solid var(--border);
      display: grid;
      gap: 8px;
      grid-template-columns: 150px minmax(0, 1fr);
      padding: 8px 0;
    }
    .result-row dt {
      color: var(--muted);
      font-weight: 700;
    }
    .result-row dd {
      margin: 0;
      overflow-wrap: anywhere;
    }
    .signal-grid {
      display: grid;
      gap: 10px;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      margin-top: 12px;
    }
    .signal {
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
    }
    .signal strong {
      display: block;
      margin-bottom: 6px;
    }
    .badge {
      color: var(--success);
      font-weight: 700;
    }
    [hidden] {
      display: none !important;
    }
    @media (max-width: 860px) {
      main, .grid, .signal-grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <header>
    <h1>Provenance Guard</h1>
    <nav aria-label="Application navigation">
      <a href="/dashboard">Dashboard</a>
      <a href="/log">Audit Log JSON</a>
      <a href="/">Service Metadata</a>
    </nav>
  </header>

  <main>
    <section aria-labelledby="submit-heading">
      <h2 id="submit-heading">Submit Content</h2>
      <div class="grid">
        <div class="field">
          <label for="creator-id">Creator ID</label>
          <input id="creator-id" type="text" value="demo-creator">
        </div>
        <div class="field">
          <label for="title">Title</label>
          <input id="title" type="text" value="Untitled">
        </div>
      </div>

      <div class="mode-switch" role="group" aria-label="Submission type">
        <button id="text-mode" type="button" aria-pressed="true">Text</button>
        <button id="image-mode" type="button" aria-pressed="false">Image Metadata</button>
      </div>

      <div id="text-panel">
        <div class="field">
          <label for="text-file">Load text file</label>
          <input id="text-file" type="file" accept=".txt,.md,text/*">
          <p id="text-file-status" class="muted">Optional: choose a text file to copy into the text box.</p>
        </div>
        <div class="field">
          <label for="content">Text to score</label>
          <textarea id="content">I wrote this draft after walking home from class and changing the last paragraph twice.</textarea>
        </div>
      </div>

      <div id="image-panel" hidden>
        <div class="field">
          <label for="image-file">Image file</label>
          <input id="image-file" type="file" accept="image/*">
          <p id="image-file-status" class="muted">The image file is not uploaded. The app scores the caption and metadata only.</p>
        </div>
        <div class="field">
          <label for="image-caption">Image description or caption</label>
          <textarea id="image-caption" placeholder="Describe the image or paste the caption here."></textarea>
        </div>
        <div class="grid">
          <div class="field">
            <label for="creation-method">Declared creation method</label>
            <input id="creation-method" type="text" placeholder="hand drawn, scanned, color corrected">
          </div>
          <div class="field">
            <label for="alt-text">Alt text</label>
            <input id="alt-text" type="text" placeholder="Short accessibility description">
          </div>
        </div>
      </div>

      <div class="actions">
        <button id="submit-button" class="primary" type="button">Score Submission</button>
        <button id="clear-button" class="secondary" type="button">Clear Result</button>
      </div>
      <div id="submit-status" class="status" hidden></div>
    </section>

    <section id="result-panel" aria-labelledby="result-heading" hidden>
      <h2 id="result-heading">Scores</h2>
      <dl id="result-list" class="result-list"></dl>
      <h3>Signals</h3>
      <div id="signals" class="signal-grid"></div>
      <h3>Ensemble Weights</h3>
      <div id="weights" class="muted"></div>

      <section aria-labelledby="appeal-heading">
        <h2 id="appeal-heading">Appeal This Result</h2>
        <div class="field">
          <label for="appeal-reasoning">Creator reasoning</label>
          <textarea id="appeal-reasoning" placeholder="Explain why this result should be reviewed."></textarea>
        </div>
        <button id="appeal-button" class="secondary" type="button">Submit Appeal</button>
        <div id="appeal-status" class="status" hidden></div>
      </section>
    </section>
  </main>

  <script>
    const state = {
      mode: "text",
      latestContentId: null,
      selectedImageFile: null
    };

    const creatorInput = document.getElementById("creator-id");
    const titleInput = document.getElementById("title");
    const textModeButton = document.getElementById("text-mode");
    const imageModeButton = document.getElementById("image-mode");
    const textPanel = document.getElementById("text-panel");
    const imagePanel = document.getElementById("image-panel");
    const textFileInput = document.getElementById("text-file");
    const textFileStatus = document.getElementById("text-file-status");
    const imageFileInput = document.getElementById("image-file");
    const imageFileStatus = document.getElementById("image-file-status");
    const contentInput = document.getElementById("content");
    const imageCaptionInput = document.getElementById("image-caption");
    const creationMethodInput = document.getElementById("creation-method");
    const altTextInput = document.getElementById("alt-text");
    const submitButton = document.getElementById("submit-button");
    const clearButton = document.getElementById("clear-button");
    const submitStatus = document.getElementById("submit-status");
    const resultPanel = document.getElementById("result-panel");
    const resultList = document.getElementById("result-list");
    const signalsElement = document.getElementById("signals");
    const weightsElement = document.getElementById("weights");
    const appealReasoning = document.getElementById("appeal-reasoning");
    const appealButton = document.getElementById("appeal-button");
    const appealStatus = document.getElementById("appeal-status");

    textModeButton.addEventListener("click", () => setMode("text"));
    imageModeButton.addEventListener("click", () => setMode("image_metadata"));
    submitButton.addEventListener("click", submitContent);
    clearButton.addEventListener("click", clearResult);
    appealButton.addEventListener("click", submitAppeal);

    textFileInput.addEventListener("change", async () => {
      const file = textFileInput.files[0];
      if (!file) {
        textFileStatus.textContent = "Optional: choose a text file to copy into the text box.";
        return;
      }
      try {
        contentInput.value = await file.text();
        if (!titleInput.value || titleInput.value === "Untitled") {
          titleInput.value = file.name;
        }
        textFileStatus.textContent = `Loaded ${file.name} (${formatBytes(file.size)}).`;
      } catch (error) {
        textFileStatus.textContent = "Could not read that file as text.";
      }
    });

    imageFileInput.addEventListener("change", () => {
      state.selectedImageFile = imageFileInput.files[0] || null;
      if (!state.selectedImageFile) {
        imageFileStatus.textContent = "The image file is not uploaded. The app scores the caption and metadata only.";
        return;
      }
      if (!titleInput.value || titleInput.value === "Untitled") {
        titleInput.value = state.selectedImageFile.name;
      }
      imageFileStatus.textContent = `Selected ${state.selectedImageFile.name} (${formatBytes(state.selectedImageFile.size)}). File bytes stay in your browser.`;
    });

    function setMode(mode) {
      state.mode = mode;
      const isText = mode === "text";
      textPanel.hidden = !isText;
      imagePanel.hidden = isText;
      textModeButton.setAttribute("aria-pressed", String(isText));
      imageModeButton.setAttribute("aria-pressed", String(!isText));
    }

    async function submitContent() {
      clearStatus(submitStatus);
      clearStatus(appealStatus);
      const payload = buildPayload();
      if (!payload) {
        return;
      }

      submitButton.disabled = true;
      submitButton.textContent = "Scoring...";
      try {
        const response = await fetch("/submit", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify(payload)
        });
        const data = await parseJson(response);
        if (!response.ok) {
          showStatus(submitStatus, data.error || `Request failed with ${response.status}.`, "error");
          return;
        }
        renderResult(data);
        showStatus(submitStatus, "Submission scored.", "success");
      } catch (error) {
        showStatus(submitStatus, "Could not reach the submission API.", "error");
      } finally {
        submitButton.disabled = false;
        submitButton.textContent = "Score Submission";
      }
    }

    function buildPayload() {
      const creatorId = creatorInput.value.trim();
      const title = titleInput.value.trim() || "Untitled";
      if (!creatorId) {
        showStatus(submitStatus, "Creator ID is required.", "error");
        return null;
      }

      if (state.mode === "text") {
        const content = contentInput.value.trim();
        if (!content) {
          showStatus(submitStatus, "Text content is required.", "error");
          return null;
        }
        return {
          creator_id: creatorId,
          title,
          content_type: "text",
          content
        };
      }

      const caption = imageCaptionInput.value.trim();
      if (!caption) {
        showStatus(submitStatus, "Image mode needs a caption or description.", "error");
        return null;
      }
      const metadata = {};
      if (state.selectedImageFile) {
        metadata.filename = state.selectedImageFile.name;
        metadata.mime_type = state.selectedImageFile.type || "unknown";
        metadata.size_bytes = state.selectedImageFile.size;
        metadata.last_modified = state.selectedImageFile.lastModified;
      }
      if (creationMethodInput.value.trim()) {
        metadata.declared_creation_method = creationMethodInput.value.trim();
      }
      if (altTextInput.value.trim()) {
        metadata.alt_text = altTextInput.value.trim();
      }

      return {
        creator_id: creatorId,
        title,
        content_type: "image_metadata",
        content: caption,
        metadata
      };
    }

    function renderResult(data) {
      state.latestContentId = data.content_id;
      resultPanel.hidden = false;
      resultList.innerHTML = "";
      addResultRow("Content ID", data.content_id);
      addResultRow("Result", data.result || data.attribution);
      addResultRow("Confidence", percent(data.confidence_score));
      addResultRow("AI probability", percent(data.ai_probability));
      addResultRow("Content type", data.content_type);
      addResultRow("Transparency label", data.transparency_label || data.label);
      if (data.verified_human_badge) {
        addResultRow("Verified badge", data.verified_human_badge, true);
      }

      const signals = [
        ["Groq/local fallback", data.signal_1 && (data.signal_1.llm_score ?? data.signal_1.ai_probability)],
        ["Stylometry", data.signal_2 && data.signal_2.ai_probability],
        ["Lexical patterns", data.signal_3 && data.signal_3.ai_probability]
      ];
      signalsElement.innerHTML = signals.map(([name, score]) => (
        `<div class="signal"><strong>${escapeHtml(name)}</strong><span>${percent(score)}</span></div>`
      )).join("");

      const weights = data.ensemble && data.ensemble.weights ? data.ensemble.weights : data.scoring.weights;
      weightsElement.textContent = Object.entries(weights || {})
        .map(([name, weight]) => `${name}: ${Math.round(weight * 100)}%`)
        .join(" | ");
    }

    function addResultRow(label, value, badge = false) {
      const row = document.createElement("div");
      row.className = "result-row";
      const term = document.createElement("dt");
      term.textContent = label;
      const detail = document.createElement("dd");
      detail.textContent = value || "";
      if (badge) {
        detail.className = "badge";
      }
      row.append(term, detail);
      resultList.append(row);
    }

    async function submitAppeal() {
      clearStatus(appealStatus);
      if (!state.latestContentId) {
        showStatus(appealStatus, "Score a submission before appealing.", "error");
        return;
      }
      const reasoning = appealReasoning.value.trim();
      if (!reasoning) {
        showStatus(appealStatus, "Appeal reasoning is required.", "error");
        return;
      }

      appealButton.disabled = true;
      appealButton.textContent = "Submitting...";
      try {
        const response = await fetch("/appeal", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            content_id: state.latestContentId,
            creator_reasoning: reasoning
          })
        });
        const data = await parseJson(response);
        if (!response.ok) {
          showStatus(appealStatus, data.error || `Request failed with ${response.status}.`, "error");
          return;
        }
        showStatus(appealStatus, `Appeal ${data.appeal_id} submitted. Status: ${data.status}.`, "success");
      } catch (error) {
        showStatus(appealStatus, "Could not reach the appeal API.", "error");
      } finally {
        appealButton.disabled = false;
        appealButton.textContent = "Submit Appeal";
      }
    }

    async function parseJson(response) {
      try {
        return await response.json();
      } catch (error) {
        return {};
      }
    }

    function clearResult() {
      state.latestContentId = null;
      resultPanel.hidden = true;
      resultList.innerHTML = "";
      signalsElement.innerHTML = "";
      weightsElement.textContent = "";
      appealReasoning.value = "";
      clearStatus(submitStatus);
      clearStatus(appealStatus);
    }

    function showStatus(element, message, type) {
      element.hidden = false;
      element.className = `status ${type}`;
      element.textContent = message;
    }

    function clearStatus(element) {
      element.hidden = true;
      element.className = "status";
      element.textContent = "";
    }

    function percent(value) {
      if (value === null || value === undefined || Number.isNaN(Number(value))) {
        return "n/a";
      }
      return `${Math.round(Number(value) * 1000) / 10}%`;
    }

    function formatBytes(size) {
      if (!Number.isFinite(size)) {
        return "unknown size";
      }
      if (size < 1024) {
        return `${size} B`;
      }
      if (size < 1024 * 1024) {
        return `${Math.round(size / 102.4) / 10} KB`;
      }
      return `${Math.round(size / 104857.6) / 10} MB`;
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }
  </script>
</body>
</html>
"""
