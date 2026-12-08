const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

const state = {
  markdown: "",
  busy: false,
  provider: document.body.dataset.provider || "gemini",
  configured: document.body.dataset.providerReady === "true",
};

const els = {
  transcript: $("#transcript"),
  count: $("#char-count"),
  generate: $("#generate-button"),
  generateLabel: $("#generate-label"),
  sample: $("#sample-button"),
  copy: $("#copy-button"),
  copyBottom: $("#copy-button-bottom"),
  empty: $("#empty-state"),
  loading: $("#loading-state"),
  error: $("#error-state"),
  errorMessage: $("#error-message"),
  minutes: $("#minutes"),
  toast: $("#toast"),
  method: $("#method-modal"),
  provider: $("#provider-status"),
  providerLabel: $("#provider-label"),
  providerModel: $("#provider-model"),
};

const SAMPLE = `[09:02] Rina: We need to decide whether the customer portal ships before the June billing cycle.
[09:03] Adi: Engineering can finish SSO by May 24, but the invoice history tab needs another week.
[09:04] Rina: Then we split the launch. Adi owns the SSO release by May 24.
[09:05] Maya: Support needs a one-page FAQ before launch. I can draft it by May 20.
[09:06] Rina: Decision: portal launch is split into two releases. Release one is SSO and account settings; release two is invoice history.
[09:07] Adi: Who signs off on the security review?
[09:08] Rina: Good question, still open. We need legal to confirm that before release one.
[09:09] Maya: We should also track support ticket volume after launch.
[09:10] Rina: Action: Maya tracks ticket volume weekly for the first month after launch.
[09:11] Adi: I will add the release checklist to the shared drive today.
[09:12] Rina: Great. Let's keep the launch copy in the portal doc, not in chat.`;

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function errorText(error) {
  const message = error?.message || String(error);
  return message.length > 320 ? `${message.slice(0, 317)}...` : message;
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "content-type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }
  if (!response.ok) {
    const detail = payload?.detail;
    const message = typeof detail === "string" ? detail : detail ? JSON.stringify(detail) : response.statusText;
    throw new Error(message || `Request failed (${response.status})`);
  }
  return payload;
}

function showToast(message, isError = false) {
  els.toast.textContent = message;
  els.toast.classList.toggle("is-error", isError);
  els.toast.hidden = false;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => {
    els.toast.hidden = true;
  }, isError ? 6000 : 3200);
}

function updateCount() {
  const count = els.transcript.value.length;
  els.count.textContent = `${count.toLocaleString()} character${count === 1 ? "" : "s"}`;
}

function setBusy(busy) {
  state.busy = busy;
  els.generate.disabled = busy;
  els.generateLabel.textContent = busy ? "Reading the room…" : "Generate minutes";
}

function evidence(quote) {
  return `<p class="evidence"><svg aria-hidden="true"><use href="#i-check"></use></svg><span>“${escapeHtml(quote)}”</span></p>`;
}

function renderDecisions(decisions) {
  if (!decisions.length) {
    $("#decision-list").innerHTML = '<li class="empty-line">No decisions recorded.</li>';
    $("#decision-count").textContent = "0";
    return;
  }
  $("#decision-list").innerHTML = decisions
    .map(
      (decision) => `
      <li>
        <p class="decision-text"><span class="mark">${escapeHtml(decision.text)}</span></p>
        ${evidence(decision.evidence)}
      </li>`
    )
    .join("");
  $("#decision-count").textContent = String(decisions.length);
}

function renderActions(actions) {
  if (!actions.length) {
    $("#action-list").innerHTML = '<li class="empty-line">No action items recorded.</li>';
    $("#action-count").textContent = "0";
    return;
  }
  $("#action-list").innerHTML = actions
    .map((action) => {
      const owner = action.owner
        ? `<span class="tag tag-owner">${escapeHtml(action.owner)}</span>`
        : '<span class="tag tag-none">Owner not stated</span>';
      const due = action.due
        ? `<span class="tag tag-due">${escapeHtml(action.due)}</span>`
        : '<span class="tag tag-none">No deadline</span>';
      return `
        <li class="action-row">
          <p class="action-task">${escapeHtml(action.task)}</p>
          <div class="action-tags">${owner}${due}</div>
          ${evidence(action.evidence)}
        </li>`;
    })
    .join("");
  $("#action-count").textContent = String(actions.length);
}

function renderQuestions(questions) {
  if (!questions.length) {
    $("#question-list").innerHTML = '<li class="empty-line">No open questions recorded.</li>';
    $("#question-count").textContent = "0";
    return;
  }
  $("#question-list").innerHTML = questions.map((question) => `<li>${escapeHtml(question)}</li>`).join("");
  $("#question-count").textContent = String(questions.length);
}

function renderWarnings(warnings) {
  const box = $("#warnings");
  if (!warnings.length) {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  $("#warning-list").innerHTML = warnings.map((warning) => `<li>${escapeHtml(warning)}</li>`).join("");
}

function renderResult(payload) {
  const minutes = payload.minutes;
  state.markdown = payload.markdown || "";
  els.empty.hidden = true;
  els.loading.hidden = true;
  els.error.hidden = true;
  els.minutes.hidden = false;
  els.copy.hidden = false;

  $("#minutes-title").textContent = minutes.title;
  $("#minutes-summary").textContent = minutes.summary;
  const seconds = (payload.meta.elapsed_ms / 1000).toFixed(1);
  $("#minutes-meta").textContent = `${payload.meta.provider} · ${payload.meta.model} · ${seconds}s · ${new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  })}`;
  renderDecisions(minutes.decisions || []);
  renderActions(minutes.action_items || []);
  renderQuestions(minutes.open_questions || []);
  renderWarnings(payload.warnings || []);
  $("#confidence").textContent = `${Math.round((minutes.confidence || 0) * 100)}%`;
  els.minutes.scrollTop = 0;
}

async function run() {
  if (state.busy) return;
  const transcript = els.transcript.value.trim();
  if (transcript.length < 40) {
    showToast("Paste at least a few lines of transcript first.", true);
    els.transcript.focus();
    return;
  }
  setBusy(true);
  els.empty.hidden = true;
  els.error.hidden = true;
  els.minutes.hidden = true;
  els.copy.hidden = true;
  els.loading.hidden = false;
  try {
    const payload = await api("/api/minutes", {
      method: "POST",
      body: JSON.stringify({ transcript }),
    });
    renderResult(payload);
  } catch (error) {
    els.loading.hidden = true;
    els.error.hidden = false;
    els.errorMessage.textContent = errorText(error);
    els.copy.hidden = true;
  } finally {
    setBusy(false);
  }
}

async function copyMarkdown() {
  if (!state.markdown) return;
  try {
    await navigator.clipboard.writeText(state.markdown);
    showToast("Markdown copied. Edit it before sending.");
  } catch {
    const helper = document.createElement("textarea");
    helper.value = state.markdown;
    document.body.append(helper);
    helper.select();
    document.execCommand("copy");
    helper.remove();
    showToast("Markdown copied. Edit it before sending.");
  }
}

function openMethod() {
  els.method.hidden = false;
  $("#close-method").focus();
}

function closeMethod() {
  els.method.hidden = true;
  $("#method-button").focus();
}

async function checkHealth() {
  try {
    const health = await api("/api/health");
    state.provider = health.provider;
    state.configured = Boolean(health.configured);
    els.providerLabel.textContent = health.provider;
    els.providerModel.textContent = health.configured ? health.model : "not configured";
    els.provider.classList.toggle("is-off", !health.configured);
  } catch {
    els.providerModel.textContent = "offline";
    els.provider.classList.add("is-off");
  }
}

function bindEvents() {
  els.transcript.addEventListener("input", updateCount);

  els.sample.addEventListener("click", () => {
    els.transcript.value = SAMPLE;
    updateCount();
    els.transcript.focus();
    els.transcript.setSelectionRange(0, 0);
    els.transcript.scrollTop = 0;
  });

  els.generate.addEventListener("click", run);
  $("#retry-button").addEventListener("click", run);
  els.copy.addEventListener("click", copyMarkdown);
  els.copyBottom.addEventListener("click", copyMarkdown);
  $("#method-button").addEventListener("click", openMethod);
  $("#close-method").addEventListener("click", closeMethod);

  els.method.addEventListener("click", (event) => {
    if (event.target === els.method) closeMethod();
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !els.method.hidden) {
      closeMethod();
      return;
    }
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      run();
    }
  });
}

updateCount();
checkHealth();
bindEvents();
