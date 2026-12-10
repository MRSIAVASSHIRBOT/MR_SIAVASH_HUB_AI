(() => {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const tokenKey = "mrh_session_token";
  let token = sessionStorage.getItem(tokenKey);
  let deviceAgentToolsAvailable = {
    registry: false,
    appLaunch: false,
  };
  let deviceAgentGrants = [];
  let deviceAgentDevices = [];
  let pendingDeviceLaunchKey = null;
  let pendingDeviceLaunchFingerprint = null;
  let mediaAssetsCache = [];
  let activeModelRunWorkflowId = null;
  let pendingModelRunIdempotencyKey = null;
  let pendingModelRunPayloadFingerprint = null;
  let activeVideoAnalysisId = sessionStorage.getItem("mrh_video_analysis_id");
  let activeVideoSceneJobId = sessionStorage.getItem("mrh_video_scene_job_id");
  let activeVideoRenderId = sessionStorage.getItem("mrh_video_render_id");
  let activeVideoRenderAnalysisId = sessionStorage.getItem("mrh_video_render_analysis_id");
  let activeVideoRenderIdentity = sessionStorage.getItem("mrh_video_render_identity")
    || (activeVideoRenderAnalysisId ? "analysis:" + activeVideoRenderAnalysisId : null);
  let pendingVideoRenderKey = sessionStorage.getItem("mrh_video_render_pending_key");
  let pendingVideoRenderAnalysisId = sessionStorage.getItem("mrh_video_render_pending_analysis_id");
  let pendingVideoRenderIdentity = sessionStorage.getItem("mrh_video_render_pending_identity");
  let pendingVideoRenderRequests = Object.create(null);
  try {
    const storedRequests = JSON.parse(sessionStorage.getItem("mrh_video_render_pending_requests") || "{}");
    if (storedRequests && typeof storedRequests === "object" && !Array.isArray(storedRequests)) {
      for (const [identity, key] of Object.entries(storedRequests)) {
        if (typeof identity === "string" && typeof key === "string"
          && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(key)) {
          pendingVideoRenderRequests[identity] = key;
        }
      }
    }
  } catch {
    pendingVideoRenderRequests = Object.create(null);
  }
  const loadedPendingIdentities = Object.keys(pendingVideoRenderRequests);
  while (loadedPendingIdentities.length > 20) {
    delete pendingVideoRenderRequests[loadedPendingIdentities.shift()];
  }
  let activeVideoRenderStatus = null;
  let activeVideoRenderAssetId = null;
  let canSubmitVideoRender = false;
  if (!token) {
    sessionStorage.removeItem("mrh_video_analysis_id");
    sessionStorage.removeItem("mrh_video_scene_job_id");
    sessionStorage.removeItem("mrh_video_render_id");
    sessionStorage.removeItem("mrh_video_render_analysis_id");
    sessionStorage.removeItem("mrh_video_render_identity");
    sessionStorage.removeItem("mrh_video_render_pending_key");
    sessionStorage.removeItem("mrh_video_render_pending_analysis_id");
    sessionStorage.removeItem("mrh_video_render_pending_identity");
    sessionStorage.removeItem("mrh_video_render_pending_requests");
    pendingVideoRenderIdentity = null;
    pendingVideoRenderRequests = Object.create(null);
    activeVideoAnalysisId = null;
    activeVideoSceneJobId = null;
    activeVideoRenderId = null;
    activeVideoRenderAnalysisId = null;
    activeVideoRenderIdentity = null;
    pendingVideoRenderKey = null;
    pendingVideoRenderAnalysisId = null;
    pendingVideoRenderIdentity = null;
  }
  let pendingVideoAnalysisKey = null;
  let pendingVideoAnalysisFingerprint = null;
  let videoPromptResults = [];
  let videoPromptAnalysisId = null;
  let videoTimelineDrafts = [];
  let activeVideoTimelineDraft = null;
  let videoRenderPreflightIdentity = null;
  let videoStoryboardControlsLocked = false;
  let videoGenerationHistoryItems = [];
  let videoGenerationHistoryCursor = null;
  let videoGenerationHistoryRequestSequence = 0;
  let videoGenerationProviders = [];
  let pendingVideoGenerationKey = sessionStorage.getItem("mrh_video_generation_pending_key");
  let pendingVideoGenerationFingerprint = sessionStorage.getItem("mrh_video_generation_pending_fingerprint");
  let videoSceneJobItems = [];
  let videoSceneJobCursor = null;
  let videoSceneJobRequestSequence = 0;
  let pendingVideoSceneJobKey = null;
  let pendingVideoSceneJobFingerprint = null;

  function currentVideoRenderIdentity() {
    const draft = activeVideoTimelineDraft
      && activeVideoTimelineDraft.analysis_id === activeVideoAnalysisId
      && activeVideoTimelineDraft.renderer_timeline
      && activeVideoTimelineDraft.renderer_timeline_sha256
      ? activeVideoTimelineDraft
      : null;
    return draft
      ? "draft:" + draft.draft_id + ":v" + draft.version + ":" + draft.renderer_timeline_sha256
      : activeVideoAnalysisId ? "analysis:" + activeVideoAnalysisId : null;
  }

  function syncVideoRenderTarget() {
    if (!activeVideoRenderId || !activeVideoRenderIdentity) return;
    const renderMayBeActive = !activeVideoRenderStatus
      || ["accepted", "running"].includes(activeVideoRenderStatus);
    if (activeVideoRenderIdentity === currentVideoRenderIdentity()) {
      $("#video-render-refresh").disabled = false;
      $("#video-render-cancel").disabled = !["accepted", "running"].includes(activeVideoRenderStatus);
      $("#video-render-submit").disabled = !canSubmitVideoRender || renderMayBeActive;
      syncStoryboardRenderButtons();
      return;
    }
    // Keep the previous job reachable even when the operator has selected
    // a newer draft revision; refresh/cancel still target this exact render ID.
    $("#video-render-refresh").disabled = false;
    $("#video-render-cancel").disabled = !["accepted", "running"].includes(activeVideoRenderStatus);
    $("#video-render-submit").disabled = !canSubmitVideoRender || renderMayBeActive;
    syncStoryboardRenderButtons();
    message(
      "#video-render-message",
      "نمایش فعلی متعلق به Timeline یا نسخهٔ دیگری است؛ دکمه‌های بررسی و لغو فقط همان Job قبلی را کنترل می‌کنند."
    );
  }

  function message(target, text, kind = "") {
    const node = $(target);
    node.textContent = text || "";
    node.className = kind ? `message ${kind}` : "message";
  }

  function element(tag, text, className = "") {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (className) node.className = className;
    return node;
  }

  let cloudflareInventoryAvailable = false;
  let cloudflareWorkerSettingsAvailable = false;
  let activeCloudflareReadGrant = false;

  function setAuthenticated(value) {
    $("#auth-panel").hidden = value;
    $("#workspace").hidden = !value;
    $("#logout-button").hidden = !value;
    $("#refresh-button").hidden = !value;
    $("#session-state").textContent = value ? "نشست فعال" : "بدون نشست";
    $("#session-state").className = value ? "status-pill" : "status-pill status-muted";
  }

  function endSession() {
    token = null;
    sessionStorage.removeItem(tokenKey);
    sessionStorage.removeItem("mrh_video_analysis_id");
    sessionStorage.removeItem("mrh_video_scene_job_id");
    sessionStorage.removeItem("mrh_video_render_pending_identity");
    sessionStorage.removeItem("mrh_video_render_pending_requests");
    pendingVideoRenderIdentity = null;
    pendingVideoRenderRequests = Object.create(null);
    activeVideoAnalysisId = null;
    canSubmitVideoRender = false;
    clearVideoRenderState();
    pendingVideoAnalysisKey = null;
    pendingVideoAnalysisFingerprint = null;
    videoPromptResults = [];
    videoTimelineDrafts = [];
    activeVideoTimelineDraft = null;
    videoPromptAnalysisId = null;
    videoGenerationHistoryRequestSequence += 1;
    videoGenerationHistoryItems = [];
    videoGenerationHistoryCursor = null;
    videoGenerationProviders = [];
    pendingVideoGenerationKey = null;
    pendingVideoGenerationFingerprint = null;
    sessionStorage.removeItem("mrh_video_generation_pending_key");
    sessionStorage.removeItem("mrh_video_generation_pending_fingerprint");
    $("#video-generation-provider-select").replaceChildren(element("option", "ابتدا Provider پیکربندی‌شده را بارگذاری کنید"));
    $("#video-generation-submit-button").disabled = true;
    message("#video-generation-submit-message", "");
    activeVideoSceneJobId = null;
    pendingVideoSceneJobKey = null;
    pendingVideoSceneJobFingerprint = null;
    videoSceneJobRequestSequence += 1;
    videoSceneJobItems = [];
    videoSceneJobCursor = null;
    $("#video-scene-job-list").replaceChildren();
    $("#video-scene-history-more").hidden = true;
    message("#video-scene-job-message", "");
    $("#video-generation-history-list").replaceChildren();
    $("#video-generation-history-more").hidden = true;
    message("#video-generation-history-message", "");
    $("#video-storyboard-panel").hidden = true;
    $("#video-storyboard-beats").replaceChildren();
    $("#video-analysis-result").replaceChildren();
    $("#video-prompt-output").value = "";
    $("#video-prompt-timeline").replaceChildren();
    $("#video-analysis-refresh").disabled = true;
    $("#video-prompt-source").replaceChildren(element("option", "پس از تکمیل تحلیل فعال می‌شود"));
    $("#video-prompt-source").disabled = true;
    $("#video-compose-prompt").disabled = true;
    $("#video-copy-prompt").disabled = true;
    $("#telegram-pairing-code").value = "";
    $("#telegram-pairing-code-panel").hidden = true;
    $("#resource-reply-config-form").reset();
    $("#resource-reply-preview").textContent = "پس از واردکردن لینک عمومی محتوا، پیش‌نمایش پیام اینجا نمایش داده می‌شود.";
    message("#resource-reply-message", "");
    cloudflareInventoryAvailable = false;
    cloudflareWorkerSettingsAvailable = false;
    activeCloudflareReadGrant = false;
    $("#cloudflare-grant-list").replaceChildren();
    $("#cloudflare-readiness").textContent = "بدون نشست";
    $("#cloudflare-readiness").className = "status-pill status-muted";
    $("#cloudflare-grant-submit").disabled = true;
    $("#cloudflare-inventory-button").disabled = true;
    $("#cloudflare-worker-settings-button").disabled = true;
    $("#cloudflare-inventory-result").textContent = "برای مشاهدهٔ Snapshot دوباره وارد شوید.";
    $("#cloudflare-worker-settings-result").textContent = "برای مشاهدهٔ تنظیمات دوباره وارد شوید.";
    message("#cloudflare-access-message", "");
    deviceAgentToolsAvailable = { registry: false, appLaunch: false };
    deviceAgentGrants = [];
    deviceAgentDevices = [];
    pendingDeviceLaunchKey = null;
    pendingDeviceLaunchFingerprint = null;
    $("#device-agent-readiness").textContent = "بدون نشست";
    $("#device-agent-readiness").className = "status-pill status-muted";
    $("#device-registry-grant-button").disabled = true;
    $("#device-app-launch-grant-button").disabled = true;
    $("#device-agent-grants-refresh").disabled = true;
    $("#device-registry-refresh-button").disabled = true;
    $("#device-agent-grant-list").replaceChildren();
    $("#device-agent-device-list").replaceChildren();
    $("#device-app-launch-device").replaceChildren(element("option", "برای مشاهدهٔ دستگاه‌ها وارد شوید"));
    $("#device-app-launch-alias").replaceChildren(element("option", "ابتدا دستگاه را انتخاب کنید"));
    $("#device-app-launch-device").disabled = true;
    $("#device-app-launch-alias").disabled = true;
    $("#device-app-launch-submit").disabled = true;
    $("#device-app-launch-result").textContent = "برای صف‌کردن درخواست دوباره وارد شوید.";
    message("#device-agent-access-message", "");
    message("#device-app-launch-message", "");
    setAuthenticated(false);
  }

  async function api(path, options = {}) {
    const headers = new Headers(options.headers || {});
    if (options.body !== undefined) headers.set("Content-Type", "application/json");
    if (token && options.auth !== false) headers.set("Authorization", `Bearer ${token}`);
    const response = await fetch(path, {
      method: options.method || "GET",
      headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body),
      cache: "no-store",
      credentials: "omit",
      redirect: "error",
      signal: options.signal,
    });
    let payload = null;
    try { payload = await response.json(); } catch { payload = null; }
    if (response.status === 401) {
      if (token && options.auth !== false) endSession();
    }
    if (!response.ok) {
      const detail = payload && payload.detail;
      const fallback = response.status === 403
        ? "این عملیات به مجوز فعال نیاز دارد."
        : `درخواست ناموفق بود (HTTP ${response.status})`;
      throw new Error(typeof detail === "string" ? detail : fallback);
    }
    return payload;
  }

  function renderEmpty(container, text) {
    container.replaceChildren(element("p", text, "muted"));
  }

  function renderRecords(containerSelector, records, renderRecord, emptyText) {
    const container = $(containerSelector);
    container.replaceChildren();
    if (!Array.isArray(records) || records.length === 0) {
      renderEmpty(container, emptyText);
      return;
    }
    for (const record of records) container.append(renderRecord(record));
  }

  function recordCard(title, body, metadata) {
    const card = element("article", undefined, "record");
    const head = element("div", undefined, "record-head");
    head.append(element("strong", title || "بدون عنوان"));
    card.append(head);
    if (body) card.append(element("p", body));
    if (metadata) card.append(element("small", metadata));
    return card;
  }

  function deleteButton(label, onDelete) {
    const button = element("button", label, "button button-quiet");
    button.type = "button";
    button.addEventListener("click", onDelete);
    return button;
  }

  function actionButton(label, onAction) {
    const button = element("button", label, "button button-secondary");
    button.type = "button";
    button.addEventListener("click", onAction);
    return button;
  }

  const TELEGRAM_SCOPE_OPTIONS = [
    { value: "status:read", label: "مشاهدهٔ وضعیت Hub" },
    { value: "models:read", label: "مشاهدهٔ کاتالوگ مدل‌ها و ارائه‌دهندگان (بدون اجرا)" },
    { value: "tools:read", label: "مشاهدهٔ کاتالوگ ابزارها (بدون اجرا)" },
    { value: "tasks:read", label: "مشاهدهٔ وضعیت و تاریخچهٔ وظایف" },
    { value: "tasks:result", label: "دریافت نتیجهٔ نهایی وظایف" },
    { value: "tasks:create", label: "ثبت وظیفه از طریق Policy Engine" },
    { value: "tasks:cancel", label: "لغو وظایف در انتظار" },
    { value: "tasks:manage", label: "تکمیل یا لغو فهرست کارهای شخصی" },
    { value: "memory:search", label: "جست‌وجو و مشاهدهٔ حافظهٔ خصوصی" },
    { value: "memory:write", label: "تأیید صریح یک یادداشت حافظه" },
    { value: "context:assemble", label: "گردآوری شواهد حافظه و دانش خصوصی" },
    { value: "video:read", label: "مشاهدهٔ Providerها، Draftها، تاریخچه و وضعیت ویدئو" },
    { value: "video:write", label: "واردکردن MP4 و اتصال به Draft ویدئویی تلگرام" },
    { value: "video:analyze", label: "ثبت تحلیل محلی مرز صحنه‌ها با FFmpeg" },
    { value: "video:render", label: "ثبت رندر محلی FFmpeg از Timeline آماده‌شده" },
    { value: "video:cancel", label: "لغو تولید یا رندر ویدئو" },
  ];

  async function loadTelegramClients() {
    try {
      const result = await api("/integrations/telegram/clients");
      renderRecords(
        "#telegram-client-list",
        result.clients,
        (client) => {
          const scopes = Array.isArray(client.scopes) ? client.scopes.join(", ") : "بدون Scope";
          const card = recordCard(
            client.label || client.client_id,
            "Telegram ID: " + client.telegram_user_id,
            [
              "وضعیت: " + client.status,
              "Client: " + client.client_id,
              "مجوزها: " + scopes,
              "آخرین استفاده: " + (client.last_seen_at || "هنوز استفاده نشده"),
              "ایجاد: " + (client.created_at || "نامشخص"),
            ].join(" · ")
          );
          if (client.status === "active") {
            const scopeEditor = document.createElement("fieldset");
            scopeEditor.className = "telegram-scope-fieldset field-wide";
            const legend = element("legend", "مدیریت مجوزهای این اتصال");
            scopeEditor.append(legend);
            const grid = document.createElement("div");
            grid.className = "checkbox-grid";
            const currentScopes = new Set(Array.isArray(client.scopes) ? client.scopes : []);
            for (const scope of TELEGRAM_SCOPE_OPTIONS) {
              const label = document.createElement("label");
              label.className = "checkbox-row";
              const checkbox = document.createElement("input");
              checkbox.type = "checkbox";
              checkbox.name = "telegram-client-scopes";
              checkbox.value = scope.value;
              checkbox.checked = currentScopes.has(scope.value);
              label.append(checkbox, document.createTextNode(scope.label));
              grid.append(label);
            }
            scopeEditor.append(grid);
            scopeEditor.append(element(
              "p",
              "تغییر مجوزها از درخواست بعدی این اتصال اعمال می‌شود؛ توکن‌ها دوباره صادر نمی‌شوند.",
              "muted"
            ));
            const saveScopes = actionButton("ذخیرهٔ مجوزها", async () => {
              const nextScopes = Array.from(
                scopeEditor.querySelectorAll('input[name="telegram-client-scopes"]:checked')
              ).map((input) => input.value).sort();
              if (!nextScopes.length) {
                message("#telegram-pairing-message", "حداقل یک مجوز باید باقی بماند.", "error");
                return;
              }
              const previousScopes = Array.from(currentScopes).sort();
              if (nextScopes.join("\n") === previousScopes.join("\n")) {
                message("#telegram-pairing-message", "مجوزها تغییری نکرده‌اند.");
                return;
              }
              if (!window.confirm(
                "تمام مجوزهای اتصال با انتخاب فعلی جایگزین شوند؟ این تغییر از درخواست بعدی ربات اعمال می‌شود."
              )) return;
              saveScopes.disabled = true;
              scopeEditor.disabled = true;
              try {
                const updated = await api(
                  "/integrations/telegram/clients/" + encodeURIComponent(client.client_id) + "/scopes",
                  { method: "PUT", body: { scopes: nextScopes } }
                );
                if (!Array.isArray(updated.scopes)
                  || updated.scopes.slice().sort().join("\n") !== nextScopes.join("\n")) {
                  throw new Error("پاسخ به‌روزرسانی مجوزها معتبر نیست.");
                }
                message("#telegram-pairing-message", "مجوزهای اتصال با موفقیت به‌روزرسانی شدند.", "success");
                await loadTelegramClients();
              } catch (error) {
                message("#telegram-pairing-message", error.message, "error");
              } finally {
                saveScopes.disabled = false;
                scopeEditor.disabled = false;
              }
            });
            card.append(scopeEditor, saveScopes);
            card.append(actionButton("لغو این اتصال", async () => {
              if (!window.confirm("دسترسی این ربات لغو شود؟ تمام Access و Refresh Tokenهای آن باطل می‌شوند.")) return;
              try {
                await api(
                  "/integrations/telegram/clients/" + encodeURIComponent(client.client_id) + "/revoke",
                  { method: "POST" }
                );
                message("#telegram-pairing-message", "اتصال لغو شد و اعتبارنامه‌های آن باطل شدند.", "success");
                await loadTelegramClients();
              } catch (error) {
                message("#telegram-pairing-message", error.message, "error");
              }
            }));
          }
          return card;
        },
        "هنوز ربات تلگرامی Pair نشده است."
      );
    } catch (error) {
      message("#telegram-pairing-message", error.message, "error");
    }
  }

  async function createTelegramPairing(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const scopes = Array.from(form.querySelectorAll('input[name="scopes"]:checked'))
      .map((input) => input.value);
    if (!scopes.length) {
      message("#telegram-pairing-message", "حداقل یک مجوز باید انتخاب شود.", "error");
      return;
    }
    const outputPanel = $("#telegram-pairing-code-panel");
    outputPanel.hidden = true;
    $("#telegram-pairing-code").value = "";
    message("#telegram-pairing-message", "در حال ساخت کد یک‌بارمصرف…");
    try {
      const result = await api("/integrations/telegram/pairing-challenges", {
        method: "POST",
        body: {
          telegram_user_id: Number(values.get("telegram_user_id")),
          client_id: String(values.get("client_id") || "").trim(),
          label: String(values.get("label") || "").trim(),
          scopes,
        },
      });
      $("#telegram-pairing-code").value = result.pairing_code;
      $("#telegram-pairing-expiry").textContent =
        "انقضا: " + new Date(result.expires_at).toLocaleString("fa-IR") +
        " · این کد فقط یک‌بار قابل استفاده است.";
      outputPanel.hidden = false;
      message("#telegram-pairing-message", "کد اتصال ساخته شد. آن را فقط در گفت‌وگوی خصوصی ربات وارد کنید.", "success");
      await loadTelegramClients();
    } catch (error) {
      message("#telegram-pairing-message", error.message, "error");
    }
  }

  function renderJobSummary(summary) {
    const counts = summary.status_counts || {};
    const workflowCounts = summary.workflow_status_counts || {};
    const entries = [
      ["کل وظایف", summary.total_tasks ?? 0],
      ["در صف", counts.queued ?? 0],
      ["در حال اجرا", counts.running ?? 0],
      ["نیازمند تأیید", counts.waiting_approval ?? 0],
      ["موفق", counts.succeeded ?? 0],
      ["ناموفق", counts.failed ?? 0],
      ["تلاش مجدد", summary.retry_scheduled ?? 0],
      ["نیازمند بازیابی", summary.recovery_required_workflows ?? 0],
      ["Lease منقضی", summary.expired_running_leases ?? 0],
      ["قدیمی‌ترین صف (ثانیه)", summary.oldest_queued_age_seconds ?? "—"],
      ["حالت اجرا", summary.execution_mode === "pull_driven" ? "Pull-driven" : "نامشخص"],
      ["اجرای خودکار", summary.automatic_execution ? "فعال" : "غیرفعال"],
    ];
    const container = $("#job-summary");
    container.replaceChildren();
    for (const [label, value] of entries) {
      const card = element("article", undefined, "status-card");
      card.append(element("small", label), element("strong", value));
      container.append(card);
    }
    const workflowTotal = Object.values(workflowCounts).reduce(
      (total, value) => total + Number(value || 0), 0
    );
    const card = element("article", undefined, "status-card");
    card.append(element("small", "کل Workflowها"), element("strong", workflowTotal));
    container.append(card);
  }

  function selectWorkflowForResume(workflowId) {
    $("#workflow-resume-form").elements.workflow_id.value = workflowId;
    $("#workflow-resume-form").scrollIntoView({ behavior: "smooth", block: "center" });
    $("#workflow-resume-form").elements.request_json.focus();
    message("#workflow-resume-message", "شناسه وارد شد؛ ورودی اصلی را دقیقاً وارد کنید.");
  }

  function selectWorkflowForReconciliation(workflow) {
    const step = workflow.steps.find((item) => item.status === "unknown_outcome");
    if (!step) return;
    const form = $("#workflow-reconciliation-form");
    form.elements.workflow_id.value = workflow.workflow_id;
    form.elements.step_number.value = String(step.step_number);
    form.scrollIntoView({ behavior: "smooth", block: "center" });
    message("#workflow-reconciliation-message", "مرحلهٔ دارای نتیجهٔ نامشخص انتخاب شد. ابتدا نتیجه را در سرویس مقصد مستقلاً بررسی کنید.");
  }

  function formatWorkflowTraceTimestamp(value) {
    if (typeof value !== "string" || !value) return "ثبت نشده";
    const timestamp = new Date(value);
    return Number.isNaN(timestamp.getTime())
      ? "نامعتبر"
      : timestamp.toLocaleString("fa-IR");
  }

  function formatWorkflowTraceDigest(value) {
    return typeof value === "string" && /^[0-9a-f]{64}$/.test(value)
      ? value.slice(0, 12) + "…"
      : "ثبت نشده";
  }

  async function appendWorkflowTracePage(taskId, container, cursor = null) {
    if (typeof taskId !== "string"
      || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(taskId)) {
      throw new Error("شناسهٔ Trace معتبر نیست.");
    }
    const params = new URLSearchParams({ limit: "50" });
    if (cursor && typeof cursor === "object") {
      if (typeof cursor.before_created_at !== "string"
        || typeof cursor.before_event_id !== "string") {
        throw new Error("نشانگر صفحه‌بندی Trace معتبر نیست.");
      }
      params.set("before_created_at", cursor.before_created_at);
      params.set("before_event_id", cursor.before_event_id);
    }
    const trace = await api(
      "/agent/traces/" + encodeURIComponent(taskId) + "?" + params.toString()
    );
    if (!trace || !Array.isArray(trace.events)) {
      throw new Error("پاسخ Timeline اجرا معتبر نیست.");
    }

    let list = container.querySelector(".workflow-trace-list");
    if (!list) {
      list = element("div", undefined, "workflow-trace-list");
      container.append(list);
    }
    if (trace.events.length === 0 && list.childElementCount === 0) {
      list.append(element("p", "هنوز رویدادی برای این اجرا ثبت نشده است.", "muted"));
    }
    for (const event of trace.events) {
      const record = event && typeof event === "object" && !Array.isArray(event)
        ? event : {};
      const metadata = record.metadata && typeof record.metadata === "object"
        && !Array.isArray(record.metadata) ? record.metadata : {};
      const item = element("article", undefined, "workflow-trace-event");
      item.append(
        element("strong", record.event_type || "رویداد نامشخص"),
        element("span", record.outcome || "وضعیت نامشخص"),
        element("small", formatWorkflowTraceTimestamp(record.created_at))
      );
      const details = [];
      if (typeof metadata.step_id === "string") details.push("مرحله: " + metadata.step_id);
      if (Number.isInteger(metadata.attempt_number)) details.push("تلاش: " + metadata.attempt_number);
      if (typeof metadata.tool_name === "string") details.push("ابزار: " + metadata.tool_name);
      if (typeof metadata.reason_code === "string") details.push("کد: " + metadata.reason_code);
      if (details.length) item.append(element("small", details.join(" · ")));
      list.append(item);
    }

    const previous = container.querySelector(".workflow-trace-more");
    if (previous) previous.remove();
    if (trace.has_more === true && trace.next_cursor) {
      let button;
      button = actionButton("رویدادهای قدیمی‌تر", async () => {
        button.disabled = true;
        try {
          await appendWorkflowTracePage(taskId, container, trace.next_cursor);
        } catch (error) {
          button.disabled = false;
          message("#workspace-message", error.message, "error");
        }
      });
      button.classList.add("workflow-trace-more");
      container.append(button);
    }
  }

  function renderWorkflowCard(workflow) {
    const title = "Workflow · " + workflow.workflow_id.slice(0, 8);
    const metadata = [
      workflow.status,
      "مرحله " + workflow.current_step,
      workflow.last_error_code || "بدون خطای ثبت‌شده",
    ].join(" · ");
    const card = recordCard(title, workflow.workflow_id, metadata);
    const actions = element("div", undefined, "workflow-actions");
    if (typeof workflow.task_id === "string"
      && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(workflow.task_id)) {
      actions.append(actionButton("Timeline اجرا", async () => {
        try {
          const previous = card.querySelector(".workflow-trace-panel");
          if (previous) previous.remove();
          const panel = element("section", undefined, "workflow-trace-panel");
          panel.setAttribute("aria-label", "Timeline اجرای Workflow");
          panel.setAttribute("aria-live", "polite");
          panel.append(element("h4", "رویدادهای اجرای Workflow"));
          panel.append(element("p", "رویدادها فقط برای مالک این وظیفه نمایش داده می‌شوند.", "muted"));
          card.append(panel);
          await appendWorkflowTracePage(workflow.task_id, panel);
        } catch (error) {
          message("#workspace-message", error.message, "error");
        }
      }));
    }
    actions.append(actionButton("جزئیات مراحل", async () => {
      try {
        const detail = await api("/agent/workflows/" + encodeURIComponent(workflow.workflow_id));
        const list = element("div", undefined, "workflow-step-list");
        for (const step of detail.steps || []) {
          const item = element("div", undefined, "workflow-step");
          const dependencies = Array.isArray(step.depends_on) && step.depends_on.length
            ? step.depends_on.join("، ")
            : "بدون پیش‌نیاز";
          item.append(
            element("strong", "مرحله " + step.step_number + " · " + step.step_name),
            element("span", step.status),
            element(
              "small",
              "شناسهٔ پایدار: " + (step.step_key || "ثبت نشده") +
              " · نوع: " + (step.step_kind || "نامشخص") +
              " · وضعیت Dependency: " + (step.dependency_state || "نامشخص")
            ),
            element("small", "پیش‌نیازها: " + dependencies),
            element(
              "small",
              "تلاش: " + (Number.isInteger(step.attempt_count) ? step.attempt_count : 0) +
              " · کد خطا: " + (step.error_code || "بدون خطا")
            ),
            element(
              "small",
              "شروع: " + formatWorkflowTraceTimestamp(step.started_at) +
              " · پایان: " + formatWorkflowTraceTimestamp(step.finished_at)
            ),
            element(
              "small",
              "Digest ورودی: " + formatWorkflowTraceDigest(step.input_digest) +
              " · Digest خروجی: " + formatWorkflowTraceDigest(step.output_digest)
            )
          );
          list.append(item);
        }
        const previous = card.querySelector(".workflow-step-list");
        if (previous) previous.remove();
        card.append(list);
      } catch (error) {
        message("#workspace-message", error.message, "error");
      }
    }));
    if (workflow.status === "paused") {
      actions.append(actionButton("آماده‌سازی ادامه", () => selectWorkflowForResume(workflow.workflow_id)));
    }
    if (workflow.status === "recovery_required") {
      actions.append(actionButton("تطبیق نتیجه", () => selectWorkflowForReconciliation(workflow)));
    }
    if (["queued", "running", "paused"].includes(workflow.status)) {
      actions.append(actionButton("لغو", async () => {
        if (!window.confirm("درخواست لغو این Workflow ثبت شود؟")) return;
        try {
          await api("/agent/workflows/" + encodeURIComponent(workflow.workflow_id) + "/cancel", { method: "POST" });
          await loadOverview();
        } catch (error) {
          message("#workspace-message", error.message, "error");
        }
      }));
    }
    card.append(actions);
    return card;
  }

  function readResumeInput() {
    const form = $("#workflow-resume-form");
    const workflowId = String(form.elements.workflow_id.value || "").trim();
    let request;
    try {
      request = JSON.parse(String(form.elements.request_json.value || ""));
    } catch {
      throw new Error("ورودی اصلی باید JSON معتبر باشد.");
    }
    if (!workflowId || !request || typeof request !== "object" || Array.isArray(request)) {
      throw new Error("شناسهٔ Workflow و یک شیء JSON معتبر لازم است.");
    }
    return { workflowId, request };
  }

  async function checkWorkflowResume() {
    try {
      const { workflowId, request } = readResumeInput();
      const result = await api(
        "/agent/workflows/" + encodeURIComponent(workflowId) + "/resume-check",
        { method: "POST", body: { request } }
      );
      message(
        "#workflow-resume-message",
        "تصمیم: " + result.decision + " · مرحلهٔ بعدی: " + (result.next_step ?? "—") + " · " + (result.reason_code || "بدون مانع"),
        result.decision === "resume" || result.decision === "finish" ? "success" : "error"
      );
    } catch (error) {
      message("#workflow-resume-message", error.message, "error");
    }
  }

  async function queueWorkflowResume(event) {
    event.preventDefault();
    try {
      const { workflowId, request } = readResumeInput();
      const result = await api(
        "/agent/workflows/" + encodeURIComponent(workflowId) + "/resume",
        { method: "POST", body: { request } }
      );
      message(
        "#workflow-resume-message",
        result.queued ? "درخواست ادامه در صف Worker قرار گرفت؛ اجرای مرحله‌ها در HTTP انجام نمی‌شود." : "درخواست ادامه ثبت شد.",
        "success"
      );
      await loadOverview();
    } catch (error) {
      message("#workflow-resume-message", error.message, "error");
    }
  }

  async function reconcileWorkflowOutcome(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const workflowId = String(form.get("workflow_id") || "").trim();
    const stepNumber = Number(form.get("step_number"));
    const outcome = String(form.get("outcome") || "");
    const digest = String(form.get("output_digest") || "").trim();
    if (outcome === "succeeded" && !/^[0-9a-f]{64}$/.test(digest)) {
      message("#workflow-reconciliation-message", "برای ثبت موفقیت، SHA-256 معتبر ۶۴ نویسه‌ای لازم است.", "error");
      return;
    }
    try {
      const result = await api(
        "/agent/workflows/" + encodeURIComponent(workflowId) + "/reconciliation",
        {
          method: "POST",
          body: {
            step_number: stepNumber,
            outcome,
            output_digest: outcome === "succeeded" ? digest : null,
          },
        }
      );
      message(
        "#workflow-reconciliation-message",
        "نتیجه ثبت شد؛ وضعیت Workflow: " + result.workflow.status + ". برای ادامه، ورودی اصلی را دوباره بررسی و ارسال کنید.",
        "success"
      );
      await loadOverview();
    } catch (error) {
      message("#workflow-reconciliation-message", error.message, "error");
    }
  }

  async function loadProjectRegistry() {
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 8_000);
    const container = $("#project-registry-list");
    const observed = $("#project-registry-observed");
    try {
      const payload = await api("/projects/registry", { signal: controller.signal });
      const projects = Array.isArray(payload.projects) ? payload.projects : [];
      container.replaceChildren();
      for (const project of projects) {
        const card = element("article", undefined, "project-card");
        const heading = element("div", undefined, "project-card-heading");
        heading.append(element("strong", project.name || project.project_id));
        heading.append(element("span", project.overall_status || project.repository_status || "unknown", "project-state"));
        card.append(heading);
        card.append(element("p", project.description || ""));
        const statuses = element("dl", undefined, "project-status-list");
        for (const [label, dimension, value] of [
          ["مخزن", "repository", project.repository_status],
          ["سرویس", "runtime", project.runtime_status],
          ["زیرساخت", "infrastructure", project.infrastructure_status],
        ]) {
          const row = element("div", undefined, "project-status-row");
          row.append(element("dt", label), element("dd", value || "unknown"));
          const observation = project.status_observations
            && project.status_observations[dimension];
          if (observation && typeof observation === "object") {
            const timestamp = typeof observation.observed_at === "string"
              ? new Date(observation.observed_at)
              : null;
            const observedLabel = timestamp && !Number.isNaN(timestamp.getTime())
              ? timestamp.toLocaleString("fa-IR")
              : observation.observed_at || "زمان نامشخص";
            row.append(element(
              "small",
              "منبع: " + (observation.source || "نامشخص")
                + " · زمان مشاهده: " + observedLabel
                + " · کد: " + (observation.reason_code || "نامشخص")
            ));
            if (dimension === "runtime" && observation.details
              && typeof observation.details === "object") {
              const runtime = observation.details;
              const details = [];
              if (typeof runtime.database === "string") details.push("پایگاه داده: " + runtime.database);
              if (typeof runtime.worker === "string") details.push("Worker: " + runtime.worker);
              if (Number.isInteger(runtime.worker_heartbeat_age_seconds)) {
                details.push("تازگی heartbeat: " + runtime.worker_heartbeat_age_seconds + " ثانیه");
              }
              if (Number.isInteger(runtime.schema_version)) details.push("نسخهٔ طرح‌واره: " + runtime.schema_version);
              if (details.length) row.append(element("small", details.join(" · ")));
            }

          } else {
            row.append(element("small", "منبع و زمان مشاهده ثبت نشده است."));
          }
          statuses.append(row);
        }
        card.append(statuses);
        const repositoryDetails = project.repository_details;
        if (repositoryDetails && typeof repositoryDetails === "object") {
          const details = element("div", undefined, "project-repository-details");
          if (typeof repositoryDetails.default_branch === "string") {
            details.append(element("small", "شاخهٔ اصلی: " + repositoryDetails.default_branch));
          }
          if (repositoryDetails.latest_commit && typeof repositoryDetails.latest_commit === "object") {
            const commit = repositoryDetails.latest_commit;
            details.append(element(
              "small",
              "آخرین Commit: " + String(commit.sha || "").slice(0, 7)
                + (commit.message ? " · " + commit.message : "")
            ));
          } else {
            details.append(element("small", "آخرین Commit: داده در دسترس نیست"));
          }
          const latestCi = repositoryDetails.latest_ci;
          if (latestCi && typeof latestCi === "object") {
            details.append(element(
              "small",
              "آخرین CI: " + (latestCi.status || "unknown")
                + (latestCi.workflow_name ? " · " + latestCi.workflow_name : "")
                + (latestCi.branch ? " · شاخه: " + latestCi.branch : "")
            ));
            if (typeof latestCi.url === "string"
              && /^https:\/\/github\.com\/MRSIAVASSHIRBOT\/[A-Za-z0-9_.-]+\/actions\/runs\/[0-9]+$/.test(latestCi.url)) {
              const ciLink = element("a", "مشاهدهٔ CI");
              ciLink.href = latestCi.url;
              ciLink.target = "_blank";
              ciLink.rel = "noopener noreferrer";
              details.append(ciLink);
            }
          }
          if (Array.isArray(repositoryDetails.open_pull_requests)) {
            details.append(element(
              "small",
              "درخواست‌های ادغام باز (نمونه): " + repositoryDetails.open_pull_requests.length
            ));
            for (const pull of repositoryDetails.open_pull_requests.slice(0, 10)) {
              if (!pull || typeof pull !== "object" || !Number.isInteger(pull.number)
                || typeof pull.title !== "string") continue;
              const expectedPrefix = "https://github.com/" + project.repository + "/pull/";
              if (typeof pull.url !== "string" || !pull.url.startsWith(expectedPrefix)
                || !/^[0-9]+$/.test(pull.url.slice(expectedPrefix.length))) continue;
              const pullLink = element("a", "PR #" + pull.number + " · " + pull.title);
              pullLink.href = pull.url;
              pullLink.target = "_blank";
              pullLink.rel = "noopener noreferrer";
              details.append(pullLink);
            }
          }
          card.append(details);
        }
        const links = element("div", undefined, "project-links");
        if (typeof project.repository_url === "string"
          && /^https:\/\/github\.com\/MRSIAVASSHIRBOT\/[A-Za-z0-9_.-]+$/.test(project.repository_url)) {
          const repositoryLink = element("a", "مخزن GitHub");
          repositoryLink.href = project.repository_url;
          repositoryLink.target = "_blank";
          repositoryLink.rel = "noopener noreferrer";
          links.append(repositoryLink);
        }
        const approvedServiceUrls = new Set([
          "https://mrsiavasshirbot.github.io/MR_SIAVASH_AI/",
        ]);
        if (approvedServiceUrls.has(project.service_url)) {
          const serviceLink = element("a", "وب‌سایت");
          serviceLink.href = project.service_url;
          serviceLink.target = "_blank";
          serviceLink.rel = "noopener noreferrer";
          links.append(serviceLink);
        }
        card.append(links);
        card.append(element("small", project.status_reason || ""));
        container.append(card);
      }
      if (!projects.length) renderEmpty(container, "پروژه‌ای در فهرست ثبت نشده است.");
      observed.textContent = payload.observed_at
        ? "زمان ثبت فهرست: " + new Date(payload.observed_at).toLocaleString("fa-IR")
        : "زمان مشاهده نامشخص";
    } catch (error) {
      renderEmpty(container, "دریافت فهرست پروژه‌ها ناموفق بود: " + error.message);
      observed.textContent = "فهرست در دسترس نیست";
    } finally {
      window.clearTimeout(timeoutId);
    }
  }

  async function inspectHostHardware() {
    const button = $("#hardware-discovery-run");
    const results = $("#hardware-discovery-results");
    const limitations = $("#hardware-discovery-limitations");
    button.disabled = true;
    message("#hardware-discovery-scope", "در حال اجرای بررسی محلیِ فقط‌خواندنی…");
    results.replaceChildren();
    limitations.textContent = "";
    try {
      const report = await api("/capabilities/hardware-report");
      const entries = [
        ["سیستم‌عامل", report.system && report.system.os ? report.system.os + " " + (report.system.os_release || "") : "نامشخص"],
        ["پردازنده", report.cpu && report.cpu.processor_label ? report.cpu.processor_label : "نامشخص"],
        ["هسته‌های منطقی", report.cpu && report.cpu.logical_cores != null ? report.cpu.logical_cores : "نامشخص"],
        ["RAM کل", report.memory && report.memory.total_gib != null ? report.memory.total_gib + " GiB" : "نامشخص"],
        ["RAM در دسترس", report.memory && report.memory.available_gib != null ? report.memory.available_gib + " GiB" : "نامشخص"],
        ["GPU", report.gpu && Array.isArray(report.gpu.adapters) && report.gpu.adapters.length
          ? report.gpu.adapters.map((item) => item.name + (item.vram_bytes != null
            ? " (" + (item.vram_bytes / (1024 ** 3)).toFixed(1) + " GiB VRAM)" : "")).join("، ") : "شناسایی نشد"],
        ["وضعیت VRAM", report.gpu && Array.isArray(report.gpu.adapters) && report.gpu.adapters.some((item) => item.vram_bytes != null)
          ? "مقدار گزارش‌شده توسط درایور/سیستم‌عامل" : "درایور یا سیستم‌عامل مقدار قابل‌اعتماد ارائه نکرد"],
        ["فضای آزاد دیسک", report.disk && report.disk.free_bytes != null
          ? (report.disk.free_bytes / (1024 ** 3)).toFixed(2) + " GiB" : "نامشخص"],
      ];
      for (const [title, value] of entries) {
        const card = element("article", undefined, "status-card");
        card.append(element("small", title), element("strong", value));
        results.append(card);
      }
      limitations.textContent = Array.isArray(report.limitations) ? report.limitations.join(" · ") : "";
      message(
        "#hardware-discovery-scope",
        report.host_scope === "api_process_runtime"
          ? "گزارش مربوط به محیط اجرای API است؛ اگر HUB داخل کانتینر یا روی سرور دیگری اجرا شود، این مشخصات الزاماً متعلق به دستگاه مرورگر یا سخت‌افزار میزبان واقعی نیست. گزارش ذخیره یا به Provider ارسال نشد."
          : "گزارش دریافت شد؛ دامنهٔ میزبان مشخص نیست.",
        "success"
      );
    } catch (error) {
      message("#hardware-discovery-scope", "بررسی سخت‌افزار ناموفق بود: " + error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function loadOverview() {
    message("#workspace-message", "در حال به‌روزرسانی…");
    // The optional project registry must not block core operator status panels.
    void loadProjectRegistry();
    const [health, ready, providers, tasks, jobs, workflows] = await Promise.allSettled([
      api("/health", { auth: false }),
      api("/ready", { auth: false }),
      api("/models/providers"),
      api("/tasks?limit=12"),
      api("/jobs/summary"),
      api("/agent/workflows?limit=50"),
    ]);
    const cards = $("#system-cards");
    cards.replaceChildren();
    const entries = [
      ["Liveness", health.status === "fulfilled" ? health.value.status : "unavailable"],
      ["Readiness", ready.status === "fulfilled" ? ready.value.status : "unavailable"],
      ["Worker", ready.status === "fulfilled" ? ready.value.worker : "not detected"],
    ];
    for (const [title, value] of entries) {
      const card = element("article", undefined, "status-card");
      card.append(element("small", title), element("strong", value));
      cards.append(card);
    }
    if (providers.status === "fulfilled") {
      renderRecords("#provider-list", providers.value.providers, (provider) => {
        const card = element("article", undefined, "provider-card");
        card.append(
          element("strong", provider.model),
          element("small", `${provider.provider} · ${provider.local ? "محلی" : "ابری"} · ${provider.health_status}`)
        );
        return card;
      }, "هیچ ارائه‌دهنده‌ای ثبت نشده است.");
    } else {
      renderEmpty($("#provider-list"), "دریافت فهرست مدل‌ها ناموفق بود.");
    }
    if (tasks.status === "fulfilled") {
      renderRecords("#task-list", tasks.value, (task) => {
        const card = recordCard(task.task_type, task.description, task.status + " · " + task.task_id);
        if (["queued", "running"].includes(task.status)) {
          card.append(actionButton("لغو وظیفه", async () => {
            if (!window.confirm("این وظیفه لغو شود؟")) return;
            try {
              await api("/jobs/" + encodeURIComponent(task.task_id) + "/cancel", { method: "POST" });
              await loadOverview();
            } catch (error) {
              message("#workspace-message", error.message, "error");
            }
          }));
        }
        return card;
      }, "هنوز کاری ثبت نشده است.");
    } else {
      renderEmpty($("#task-list"), "دریافت صف کارها ناموفق بود.");
    }
    if (jobs.status === "fulfilled") {
      renderJobSummary(jobs.value);
    } else {
      renderEmpty($("#job-summary"), "دریافت آمار Job Engine ناموفق بود.");
    }
    if (workflows.status === "fulfilled") {
      renderRecords("#workflow-list", workflows.value.workflows, renderWorkflowCard, "هنوز Workflowای ثبت نشده است.");
    } else {
      renderEmpty($("#workflow-list"), "دریافت گردش‌کارها ناموفق بود.");
    }
    const failures = [health, ready, providers, tasks, jobs, workflows].filter((item) => item.status === "rejected").length;
    message("#workspace-message", failures ? `به‌روزرسانی انجام شد؛ ${failures} بخش در دسترس نبود.` : "وضعیت به‌روز شد.", failures ? "error" : "success");
  }

  async function downloadOpenMontageHandoff(draftId, title = "video") {
    if (!token) throw new Error("نشست فعال برای دریافت بسته وجود ندارد.");
    const response = await fetch(
      "/content/drafts/" + encodeURIComponent(draftId) + "/openmontage-export",
      {
        headers: { Authorization: "Bearer " + token },
        cache: "no-store",
        credentials: "omit",
        redirect: "error",
      }
    );
    if (response.status === 401) endSession();
    if (!response.ok) {
      let payload = null;
      try { payload = await response.json(); } catch { payload = null; }
      const detail = payload && payload.detail;
      throw new Error(typeof detail === "string" ? detail : "ساخت بستهٔ OpenMontage ناموفق بود (HTTP " + response.status + ")");
    }
    const blob = await response.blob();
    if (!blob.size || blob.size > 120_000_000) {
      throw new Error("اندازهٔ بستهٔ OpenMontage خارج از محدودهٔ مجاز است.");
    }
    const safeTitle = String(title).replace(/[^\p{L}\p{N}._-]+/gu, "-").replace(/^-+|-+$/g, "").slice(0, 48) || "video";
    const objectUrl = URL.createObjectURL(blob);
    const link = element("a", "");
    link.href = objectUrl;
    link.download = safeTitle + "-openmontage-handoff.zip";
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
  }

  async function downloadMediaAsset(assetId, filename = "media") {
    if (!token) throw new Error("نشست فعال برای دریافت رسانه وجود ندارد.");
    const response = await fetch(
      "/content/assets/" + encodeURIComponent(assetId) + "/file",
      {
        headers: { Authorization: "Bearer " + token },
        cache: "no-store",
        credentials: "omit",
        redirect: "error",
      }
    );
    if (response.status === 401) endSession();
    if (!response.ok) {
      throw new Error("دریافت رسانه ناموفق بود (HTTP " + response.status + ")");
    }
    const blob = await response.blob();
    if (!blob.size || blob.size > 100_000_000) {
      throw new Error("اندازهٔ فایل رسانه خارج از محدودهٔ مجاز است.");
    }
    const objectUrl = URL.createObjectURL(blob);
    const link = element("a", "");
    link.href = objectUrl;
    link.download = filename || "media";
    link.hidden = true;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
  }

  async function loadMediaAssets() {
    const response = await api("/content/assets?limit=100");
    mediaAssetsCache = Array.isArray(response.assets) ? response.assets : [];
    updateVideoAssetOptions();
    updateVideoSceneAssetOptions();
    const select = $("#draft-media-select");
    const selected = select.value;
    select.replaceChildren(element("option", "بدون رسانه"));
    select.options[0].value = "";
    for (const asset of mediaAssetsCache) {
      const sizeMb = (Number(asset.file_size || 0) / (1024 * 1024)).toFixed(1);
      const option = element(
        "option",
        `${asset.original_filename} · ${asset.media_type} · ${sizeMb} MB`
      );
      option.value = asset.asset_id;
      select.append(option);
    }
    if (mediaAssetsCache.some((asset) => asset.asset_id === selected)) select.value = selected;
    updateMediaSelectAvailability();
    renderRecords("#media-asset-list", mediaAssetsCache, (asset) => {
      const sizeMb = (Number(asset.file_size || 0) / (1024 * 1024)).toFixed(1);
      const card = recordCard(
        asset.original_filename,
        asset.media_type,
        `${sizeMb} MB · ${asset.processing_status} · ${asset.asset_id}`
      );
      const download = element("button", "دانلود رسانه", "button button-quiet");
      download.type = "button";
      download.addEventListener("click", async () => {
        try {
          await downloadMediaAsset(asset.asset_id, asset.original_filename || "media");
          message("#media-message", "دانلود رسانه آغاز شد.", "success");
        } catch (error) {
          message("#media-message", error.message, "error");
        }
      });
      card.append(download);
      card.append(deleteButton("حذف رسانه", async () => {
        if (!window.confirm("این فایل رسانه‌ای حذف شود؟ اگر در تاریخچهٔ پیش‌نویس استفاده شده باشد، حذف رد می‌شود.")) return;
        try {
          await api(`/content/assets/${encodeURIComponent(asset.asset_id)}`, { method: "DELETE" });
          await loadMediaAssets();
          message("#media-message", "رسانه حذف شد.", "success");
        } catch (error) {
          message("#media-message", error.message, "error");
        }
      }));
      return card;
    }, "هنوز رسانه‌ای آپلود نشده است.");
    return mediaAssetsCache;
  }

  function updateVideoAssetOptions() {
    const select = $("#video-analysis-assets");
    if (!select) return;
    const selected = new Set(Array.from(select.selectedOptions).map((option) => option.value));
    const videos = mediaAssetsCache.filter((asset) =>
      ["video/mp4", "video/quicktime"].includes(asset.media_type)
    );
    select.replaceChildren();
    if (!videos.length) {
      const option = element("option", "ویدئوی MP4 در کتابخانه وجود ندارد");
      option.value = "";
      option.disabled = true;
      select.append(option);
      return;
    }
    for (const asset of videos) {
      const option = element(
        "option",
        `${asset.original_filename} · ${(Number(asset.file_size || 0) / (1024 * 1024)).toFixed(1)} MB`
      );
      option.value = asset.asset_id;
      option.selected = selected.has(asset.asset_id);
      select.append(option);
    }
  }


  function updateVideoSceneAssetOptions() {
    const select = $("#video-scene-asset");
    if (!select) return;
    const selected = select.value;
    const videos = mediaAssetsCache.filter((asset) =>
      ["video/mp4", "video/quicktime"].includes(asset.media_type)
    );
    select.replaceChildren();
    if (!videos.length) {
      const option = element("option", "ویدئوی سازگار در کتابخانه وجود ندارد");
      option.value = "";
      option.disabled = true;
      select.append(option);
      return;
    }
    for (const asset of videos) {
      const sizeMb = (Number(asset.file_size || 0) / (1024 * 1024)).toFixed(1);
      const option = element("option", asset.original_filename + " · " + sizeMb + " MB");
      option.value = asset.asset_id;
      select.append(option);
    }
    if (videos.some((asset) => asset.asset_id === selected)) select.value = selected;
  }

  function renderVideoSceneJobs() {
    const container = $("#video-scene-job-list");
    if (!container) return;
    container.replaceChildren();
    const labels = {
      queued: "در صف Worker محلی",
      running: "در حال تشخیص مرز صحنه‌ها",
      succeeded: "تحلیل تکمیل شد",
      failed: "تحلیل ناموفق",
      cancelled: "لغو شد",
      rejected: "رد شد",
    };
    for (const job of videoSceneJobItems) {
      const result = job.result && typeof job.result === "object" ? job.result : null;
      const statusText = labels[job.status] || job.status || "نامشخص";
      const card = recordCard(
        "تحلیل صحنهٔ محلی",
        statusText,
        job.job_id + " · آخرین تغییر: " + (job.updated_at || job.created_at || "نامشخص")
      );
      if (result) {
        const timestamps = Array.isArray(result.scene_start_times)
          ? result.scene_start_times.filter((value) => Number.isFinite(value))
          : [];
        let detail = "تعداد صحنه: " + (Number.isInteger(result.scene_count) ? result.scene_count : timestamps.length);
        if (timestamps.length) {
          detail += " · زمان شروع: " + timestamps.map((value) => Number(value).toFixed(2)).join("، ") + " ثانیه";
        }
        if (result.truncated) detail += " · نتیجه به سقف مرزها رسیده است";
        card.append(element("small", detail));
      }
      if (job.error_code) {
        card.append(element("small", "کد خطا: " + job.error_code, "message error"));
      }
      if (["queued", "running"].includes(job.status)) {
        card.append(actionButton("لغو تحلیل", () => cancelVideoSceneJob(job.job_id)));
      }
      container.append(card);
    }
    if (!videoSceneJobItems.length) {
      renderEmpty(container, "هنوز تحلیل صحنه‌ای ثبت نشده است.");
    }
    $("#video-scene-history-more").hidden = !videoSceneJobCursor;
  }

  async function loadVideoSceneJobs(append = false) {
    if (append && !videoSceneJobCursor) return;
    const sequence = ++videoSceneJobRequestSequence;
    const refreshButton = $("#video-scene-history-refresh");
    const moreButton = $("#video-scene-history-more");
    refreshButton.disabled = true;
    if (append) moreButton.disabled = true;
    message(
      "#video-scene-job-message",
      append ? "در حال دریافت صفحهٔ بعدی…" : "در حال دریافت تاریخچهٔ تحلیل صحنه…"
    );
    const params = new URLSearchParams({ limit: "20" });
    if (append && videoSceneJobCursor) params.set("cursor", videoSceneJobCursor);
    try {
      const payload = await api("/video-intelligence/scene-jobs?" + params.toString());
      if (sequence !== videoSceneJobRequestSequence) return;
      const incoming = Array.isArray(payload.items) ? payload.items : [];
      if (append) {
        const merged = new Map(videoSceneJobItems.map((item) => [item.job_id, item]));
        for (const item of incoming) merged.set(item.job_id, item);
        videoSceneJobItems = Array.from(merged.values());
      } else {
        videoSceneJobItems = incoming;
      }
      videoSceneJobCursor = typeof payload.next_cursor === "string" ? payload.next_cursor : null;
      renderVideoSceneJobs();
      message(
        "#video-scene-job-message",
        videoSceneJobItems.length
          ? videoSceneJobItems.length + " تحلیل در تاریخچه بارگذاری شده است."
          : "هنوز تحلیل صحنه‌ای ثبت نشده است.",
        "success"
      );
    } catch (error) {
      if (sequence === videoSceneJobRequestSequence) {
        message("#video-scene-job-message", error.message, "error");
      }
    } finally {
      if (sequence === videoSceneJobRequestSequence) {
        refreshButton.disabled = false;
        moreButton.disabled = false;
      }
    }
  }

  async function submitVideoSceneJob(event) {
    event.preventDefault();
    const assetId = $("#video-scene-asset").value;
    const threshold = Number($("#video-scene-threshold").value);
    const maxSceneChanges = Number($("#video-scene-max-changes").value);
    if (!assetId) {
      message("#video-scene-job-message", "ابتدا یک ویدئوی متعلق به حساب خود انتخاب کنید.", "error");
      return;
    }
    if (!Number.isFinite(threshold) || threshold < 0.05 || threshold > 0.95) {
      message("#video-scene-job-message", "آستانه باید بین ۰٫۰۵ و ۰٫۹۵ باشد.", "error");
      return;
    }
    if (!Number.isInteger(maxSceneChanges) || maxSceneChanges < 1 || maxSceneChanges > 24) {
      message("#video-scene-job-message", "حداکثر مرزها باید عدد صحیح بین ۱ تا ۲۴ باشد.", "error");
      return;
    }
    const fingerprint = JSON.stringify({
      asset_id: assetId,
      threshold,
      max_scene_changes: maxSceneChanges,
    });
    if (!pendingVideoSceneJobKey || pendingVideoSceneJobFingerprint !== fingerprint) {
      if (!window.crypto || typeof window.crypto.randomUUID !== "function") {
        message("#video-scene-job-message", "مرورگر از تولید شناسهٔ امن درخواست پشتیبانی نمی‌کند.", "error");
        return;
      }
      pendingVideoSceneJobKey = window.crypto.randomUUID();
      pendingVideoSceneJobFingerprint = fingerprint;
    }
    const button = $("#video-scene-submit");
    button.disabled = true;
    try {
      const accepted = await api(
        "/video-intelligence/assets/" + encodeURIComponent(assetId) + "/scene-jobs",
        {
          method: "POST",
          headers: { "Idempotency-Key": pendingVideoSceneJobKey },
          body: { threshold, max_scene_changes: maxSceneChanges },
        }
      );
      if (typeof accepted.job_id !== "string") {
        throw new Error("پاسخ API شناسهٔ Job معتبر ندارد.");
      }
      activeVideoSceneJobId = accepted.job_id;
      sessionStorage.setItem("mrh_video_scene_job_id", activeVideoSceneJobId);
      pendingVideoSceneJobKey = null;
      pendingVideoSceneJobFingerprint = null;
      message(
        "#video-scene-job-message",
        accepted.created === false
          ? "درخواست تکراری به همان Job قبلی متصل شد."
          : "تحلیل محلی در صف Worker ثبت شد؛ هیچ Provider بیرونی فراخوانی نشده است.",
        "success"
      );
      await loadVideoSceneJobs();
    } catch (error) {
      message("#video-scene-job-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function refreshActiveVideoSceneJob() {
    if (!activeVideoSceneJobId) {
      await loadVideoSceneJobs();
      return;
    }
    try {
      const job = await api(
        "/video-intelligence/scene-jobs/" + encodeURIComponent(activeVideoSceneJobId)
      );
      const merged = new Map(videoSceneJobItems.map((item) => [item.job_id, item]));
      merged.set(job.job_id, job);
      videoSceneJobItems = Array.from(merged.values());
      renderVideoSceneJobs();
      message("#video-scene-job-message", "وضعیت Job: " + (job.status || "نامشخص") + ".", "success");
    } catch (error) {
      message("#video-scene-job-message", error.message, "error");
    }
  }

  async function cancelVideoSceneJob(jobId) {
    if (!window.confirm("درخواست لغو این تحلیل محلی ثبت شود؟")) return;
    try {
      const job = await api(
        "/video-intelligence/scene-jobs/" + encodeURIComponent(jobId) + "/cancel",
        { method: "POST" }
      );
      const merged = new Map(videoSceneJobItems.map((item) => [item.job_id, item]));
      merged.set(job.job_id, job);
      videoSceneJobItems = Array.from(merged.values());
      renderVideoSceneJobs();
      message("#video-scene-job-message", "وضعیت پس از درخواست لغو: " + (job.status || "نامشخص") + ".", "success");
    } catch (error) {
      message("#video-scene-job-message", error.message, "error");
    }
  }

  function renderVideoAnalysis(analysis) {
    const incomingAnalysisId = analysis.analysis_id || activeVideoAnalysisId;
    if (videoPromptAnalysisId !== incomingAnalysisId) {
      videoPromptAnalysisId = incomingAnalysisId;
      videoPromptResults = [];
      videoTimelineDrafts = [];
      activeVideoTimelineDraft = null;
      $("#video-storyboard-panel").hidden = true;
      $("#video-storyboard-beats").replaceChildren();
      $("#video-prompt-output").value = "";
      $("#video-prompt-timeline").replaceChildren();
    }
    const container = $("#video-analysis-result");
    container.replaceChildren();
    const labels = {
      accepted: "در صف اجرا",
      running: "در حال تحلیل",
      completed: "تحلیل تکمیل شد",
      failed: "تحلیل ناموفق",
      cancelled: "لغو شد",
    };
    const statusText = labels[analysis.status] || analysis.status || "نامشخص";
    container.append(recordCard(
      "وضعیت Job",
      statusText,
      `شناسه: ${analysis.analysis_id || activeVideoAnalysisId} · آخرین به‌روزرسانی: ${analysis.updated_at || "نامشخص"}`
    ));

    const result = analysis.result;
    const semantic = result && result.semantic_visual_analysis;
    const canCompose = analysis.status === "completed"
      && semantic && semantic.status === "completed"
      && Array.isArray(semantic.assets)
      && semantic.assets.length > 0
      && semantic.assets.every((asset) => asset.status === "completed");
    const source = $("#video-prompt-source");
    const previousAssetId = source.value;
    source.replaceChildren();
    if (canCompose) {
      for (const asset of semantic.assets) {
        const media = mediaAssetsCache.find((item) => item.asset_id === asset.asset_id);
        const option = element("option", media ? media.original_filename : asset.asset_id);
        option.value = asset.asset_id;
        source.append(option);
      }
      source.disabled = videoStoryboardControlsLocked;
      if (semantic.assets.some((asset) => asset.asset_id === previousAssetId)) {
        source.value = previousAssetId;
      }
    } else {
      const option = element(
        "option",
        analysis.status === "completed"
          ? "تحلیل معنایی معتبر در دسترس نیست"
          : "پس از تکمیل تحلیل فعال می‌شود"
      );
      option.value = "";
      source.append(option);
      source.disabled = true;
    }
    $("#video-compose-prompt").disabled = !canCompose;
    if (videoPromptResults.length) {
      renderSelectedVideoPrompt();
    } else {
      $("#video-copy-prompt").disabled = true;
      $("#video-prompt-output").value = "";
      $("#video-prompt-timeline").replaceChildren();
    }

    if (result) {
      const assets = Array.isArray(result.assets) ? result.assets : [];
      for (const asset of assets) {
        const technical = asset.technical_metadata || {};
        container.append(recordCard(
          mediaAssetsCache.find((item) => item.asset_id === asset.asset_id)?.original_filename || asset.asset_id,
          `وضعیت فنی: ${technical.metadata_status || "نامشخص"} · فریم نمونه: ${asset.keyframe_count ?? "—"} · مرزهای صحنه: ${Array.isArray(asset.scene_start_timestamps) ? asset.scene_start_timestamps.length : 0}`,
          `مدت بررسی: ${asset.analysis_window_seconds ?? "—"} ثانیه · تحلیل صوت: ${asset.audio_analysis || result.audio_analysis || "انجام نشده"}`
        ));
      }
      const semanticLabel = semantic ? semantic.status : "unavailable";
      container.append(element(
        "p",
        `تحلیل معنایی: ${semanticLabel}. تحلیل صوتی در این مسیر اجرا نمی‌شود؛ رندر MP4 بی‌صدا و برش مستقیم در بخش جداگانه در دسترس است.`,
        "muted"
      ));
    } else if (analysis.error_code) {
      container.append(element("p", `کد خطا: ${analysis.error_code}`, "message error"));
    }
    $("#video-analysis-refresh").disabled = !activeVideoAnalysisId;
    const timeline = result && result.timeline;
    canSubmitVideoRender = analysis.status === "completed"
      && timeline && Array.isArray(timeline.video_track) && timeline.video_track.length > 0;
    $("#video-render-submit").disabled = !canSubmitVideoRender
      || (Boolean(activeVideoRenderId) && !activeVideoRenderStatus)
      || ["accepted", "running"].includes(activeVideoRenderStatus);
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
  }

  function syncStoryboardRenderButtons() {
    const hasDraft = Boolean(activeVideoTimelineDraft);
    const hasSelectedPrompt = videoPromptResults.some(
      (item) => item.asset_id === $("#video-prompt-source").value
    );
    const renderMayBeActive = Boolean(activeVideoRenderId)
      && (!activeVideoRenderStatus || ["accepted", "running"].includes(activeVideoRenderStatus));
    const mutationBlocked = videoStoryboardControlsLocked || renderMayBeActive;
    const preparedRenderIdentity = currentVideoRenderIdentity();
    const hasPreparedRendererTimeline = Boolean(
      preparedRenderIdentity && preparedRenderIdentity.startsWith("draft:")
    );
    const preflightMatches = hasPreparedRendererTimeline
      && videoRenderPreflightIdentity === preparedRenderIdentity;
    $("#video-render-preflight").disabled = !hasPreparedRendererTimeline || videoStoryboardControlsLocked;
    $("#video-render-submit").disabled = !canSubmitVideoRender
      || mutationBlocked
      || (hasPreparedRendererTimeline && !preflightMatches);
    $("#video-storyboard-prepare-render-timeline").disabled = !hasDraft || mutationBlocked;
    $("#video-storyboard-save").disabled = !hasSelectedPrompt || mutationBlocked;
    $("#video-storyboard-compose").disabled = !hasSelectedPrompt || mutationBlocked;
    $("#video-storyboard-new").disabled = !hasSelectedPrompt || mutationBlocked;
    $("#video-storyboard-add-beat").disabled = !hasSelectedPrompt || mutationBlocked
      || $("#video-storyboard-beats").querySelectorAll("article.record").length >= 20;
  }

  function lockVideoStoryboardControls() {
    const nodes = [
      $("#video-analysis-submit"),
      $("#video-render-submit"),
      $("#video-render-preflight"),
      $("#video-prompt-source"),
      $("#video-storyboard-draft-select"),
      $("#video-storyboard-add-beat"),
      $("#video-storyboard-save"),
      $("#video-storyboard-compose"),
      $("#video-storyboard-new"),
      ...Array.from($("#video-storyboard-beats").querySelectorAll("input, textarea, button")),
    ].filter(Boolean);
    const previous = nodes.map((node) => node.disabled);
    videoStoryboardControlsLocked = true;
    nodes.forEach((node) => { node.disabled = true; });
    $("#video-storyboard-prepare-render-timeline").disabled = true;
    return () => {
      videoStoryboardControlsLocked = false;
      if (!token) return;
      nodes.forEach((node, index) => { node.disabled = previous[index]; });
      syncStoryboardRenderButtons();
      syncVideoRenderTarget();
    };
  }

  function clearVideoRenderState() {
    activeVideoRenderId = null;
    activeVideoRenderAnalysisId = null;
    activeVideoRenderIdentity = null;
    activeVideoRenderStatus = null;
    activeVideoRenderAssetId = null;
    pendingVideoRenderKey = null;
    pendingVideoRenderAnalysisId = null;
    pendingVideoRenderIdentity = null;
    sessionStorage.removeItem("mrh_video_render_id");
    sessionStorage.removeItem("mrh_video_render_analysis_id");
    sessionStorage.removeItem("mrh_video_render_identity");
    sessionStorage.removeItem("mrh_video_render_pending_key");
    sessionStorage.removeItem("mrh_video_render_pending_analysis_id");
    sessionStorage.removeItem("mrh_video_render_pending_identity");
    $("#video-render-result").replaceChildren();
    $("#video-render-preflight-result").replaceChildren();
    $("#video-render-preflight-message").textContent = "";
    $("#video-render-preflight").disabled = true;
    $("#video-render-refresh").disabled = true;
    $("#video-render-cancel").disabled = true;
    $("#video-render-submit").disabled = !canSubmitVideoRender;
    $("#video-storyboard-prepare-render-timeline").disabled = !activeVideoTimelineDraft;
    message("#video-render-message", "");
  }

  const videoRenderStatusLabels = {
    accepted: "در صف اجرا",
    running: "در حال رندر",
    completed: "رندر تکمیل شد",
    failed: "رندر ناموفق",
    cancelled: "لغو شد",
  };

  function renderVideoRender(render) {
    activeVideoRenderStatus = render.status || null;
    activeVideoRenderAssetId = render.output_asset_id || null;
    const container = $("#video-render-result");
    container.replaceChildren();
    const statusText = videoRenderStatusLabels[render.status] || render.status || "نامشخص";
    container.append(recordCard(
      "وضعیت رندر",
      statusText,
      "شناسه: " + (render.render_id || activeVideoRenderId || "—")
        + " · هدف: " + (activeVideoRenderIdentity || "نامشخص")
        + " · آخرین به‌روزرسانی: " + (render.updated_at || "نامشخص")
    ));
    if (render.error_code) {
      container.append(element("p", "کد خطا: " + render.error_code, "message error"));
    }
    if (render.status === "completed" && activeVideoRenderAssetId) {
      const download = element("button", "دریافت فایل MP4", "button button-primary");
      download.type = "button";
      download.addEventListener("click", downloadRenderedVideo);
      container.append(download);
      container.append(element("p", "شناسهٔ رسانهٔ خروجی: " + activeVideoRenderAssetId, "muted"));
      const metadata = render.output_metadata;
      if (metadata && typeof metadata === "object") {
        const details = [];
        if (Number.isInteger(metadata.width) && Number.isInteger(metadata.height)) {
          details.push(metadata.width + "×" + metadata.height);
        }
        if (typeof metadata.duration_seconds === "number") {
          details.push(metadata.duration_seconds.toFixed(2) + " ثانیه");
        }
        if (Number.isInteger(metadata.file_size)) {
          details.push((metadata.file_size / 1_000_000).toFixed(2) + " MB");
        }
        if (typeof metadata.has_audio === "boolean") {
          details.push(metadata.has_audio ? "ترک صوتی منبع موجود است" : "بدون صدای منبع");
        }
        if (details.length) container.append(element("p", details.join(" · "), "muted"));
      }
    }
    const active = ["accepted", "running"].includes(render.status);
    $("#video-render-refresh").disabled = !activeVideoRenderId;
    $("#video-render-cancel").disabled = !active;
    $("#video-render-submit").disabled = !canSubmitVideoRender || active;
    syncVideoRenderTarget();
  }

  async function refreshVideoRender() {
    if (!activeVideoRenderId) {
      message("#video-render-message", "هنوز درخواست رندری ثبت نشده است.", "error");
      return;
    }
    const renderId = activeVideoRenderId;
    const renderIdentity = activeVideoRenderIdentity;
    try {
      const render = await api("/video-intelligence/renders/" + encodeURIComponent(renderId));
      if (
        activeVideoRenderId !== renderId
        || activeVideoRenderIdentity !== renderIdentity
      ) {
        syncVideoRenderTarget();
        return;
      }
      renderVideoRender(render);
      const statusText = render.status === "completed"
        ? "فایل MP4 آمادهٔ دریافت است."
        : render.status === "failed"
          ? "رندر ناموفق بود: " + (render.error_code || "خطای نامشخص")
          : render.status === "cancelled"
            ? "رندر لغو شد."
            : "وضعیت فعلی: " + (videoRenderStatusLabels[render.status] || render.status) + ".";
      const targetNote = renderIdentity && renderIdentity !== currentVideoRenderIdentity()
        ? " این Job متعلق به نسخهٔ دیگری است و وضعیت آن مستقل از Draft فعلی است."
        : "";
      message("#video-render-message", statusText + targetNote, render.status === "failed" ? "error" : "success");
    } catch (error) {
      if (activeVideoRenderId === renderId && activeVideoRenderIdentity === renderIdentity) {
        message("#video-render-message", error.message, "error");
      }
    }
  }

  function renderVideoRenderPreflight(result) {
    const container = $("#video-render-preflight-result");
    container.replaceChildren();
    const warningCount = Array.isArray(result.warnings) ? result.warnings.length : 0;
    container.append(element(
      "p",
      result.ready
        ? "پیش‌نیازهای اصلی آماده‌اند" + (warningCount ? " · هشدار: " + warningCount : "") + " · هیچ Jobی ایجاد نشده است."
        : "رندر هنوز آماده نیست؛ موارد ناموفق را برطرف کن.",
      result.ready ? "message success" : "message error"
    ));
    const labels = {
      timeline_integrity: "یکپارچگی Timeline",
      analysis_completed: "تکمیل تحلیل منبع",
      source_bounds: "محدوده کلیپ‌ها و مالکیت منابع",
      source_files: "فایل‌های رسانه‌ای منبع",
      ffmpeg_available: "دسترسی به FFmpeg",
      ffprobe_available: "دسترسی به FFprobe",
      output_storage: "ذخیره‌سازی خروجی",
      disk_space: "فضای آزاد دیسک"
    };
    const statuses = { pass: "موفق", warning: "هشدار", fail: "ناموفق" };
    for (const check of Array.isArray(result.checks) ? result.checks : []) {
      const card = element("article", undefined, "record");
      const status = statuses[check.status] || "نامشخص";
      card.append(
        element("strong", labels[check.code] || check.code),
        element("p", status + " · " + (check.detail || ""), "muted")
      );
      container.append(card);
    }
    container.append(element(
      "p",
      "این بررسی فقط یک تصویر لحظه‌ای و بدون تغییر وضعیت است؛ Worker پیش از اجرا، مالکیت و فایل‌ها را دوباره بررسی می‌کند.",
      "muted"
    ));
  }

  async function preflightVideoRender() {
    const draft = activeVideoTimelineDraft;
    if (!draft || !draft.renderer_timeline || !draft.renderer_timeline_sha256) {
      message("#video-render-preflight-message", "ابتدا Timeline رندر را آماده و ذخیره کن.", "error");
      return;
    }
    const button = $("#video-render-preflight");
    button.disabled = true;
    $("#video-render-preflight-result").replaceChildren();
    message(
      "#video-render-preflight-message",
      "در حال بررسی فایل‌ها و ابزارهای محلی؛ هیچ رندر یا Providerی اجرا نمی‌شود…"
    );
    const requestIdentity = currentVideoRenderIdentity();
    try {
      const result = await api(
        "/video-intelligence/timeline-drafts/" + encodeURIComponent(draft.draft_id) + "/render-preflight"
      );
      videoRenderPreflightIdentity = result.ready === true
        && currentVideoRenderIdentity() === requestIdentity
        ? requestIdentity
        : null;
      renderVideoRenderPreflight(result);
      message(
        "#video-render-preflight-message",
        result.ready
          ? "پیش‌بررسی کامل شد؛ ثبت رندر همچنان فقط با اقدام جداگانه انجام می‌شود."
          : "پیش‌بررسی کامل شد؛ ابتدا موانع مشخص‌شده را برطرف کن.",
        result.ready ? "success" : "error"
      );
    } catch (error) {
      videoRenderPreflightIdentity = null;
      message("#video-render-preflight-message", error.message, "error");
    } finally {
      syncStoryboardRenderButtons();
    }
  }

  async function submitVideoRender() {
    const requestAnalysisId = activeVideoAnalysisId;
    if (
      activeVideoRenderId
      && (!activeVideoRenderStatus || ["accepted", "running"].includes(activeVideoRenderStatus))
    ) {
      message("#video-render-message", "یک رندر قبلی هنوز فعال است؛ ابتدا وضعیت آن را تازه‌سازی یا لغو کنید.", "error");
      return;
    }
    if (!requestAnalysisId || !canSubmitVideoRender) {
      message("#video-render-message", "ابتدا تحلیل کامل با Timeline معتبر لازم است.", "error");
      return;
    }
    const selectedDraft = activeVideoTimelineDraft
      && activeVideoTimelineDraft.analysis_id === requestAnalysisId
      ? activeVideoTimelineDraft
      : null;
    if (
      selectedDraft
      && (selectedDraft.renderer_timeline || selectedDraft.renderer_timeline_sha256)
      && (!selectedDraft.renderer_timeline || !selectedDraft.renderer_timeline_sha256)
    ) {
      message("#video-render-message", "Timeline این Draft ناقص است؛ ابتدا «آماده‌سازی Timeline رندر» را اجرا کنید.", "error");
      return;
    }
    const rendererDraft = selectedDraft
      && selectedDraft.renderer_timeline
      && selectedDraft.renderer_timeline_sha256
      ? selectedDraft
      : null;
    const requestIdentity = rendererDraft
      ? "draft:" + rendererDraft.draft_id + ":v" + rendererDraft.version
        + ":" + rendererDraft.renderer_timeline_sha256
      : "analysis:" + requestAnalysisId;
    if (rendererDraft && videoRenderPreflightIdentity !== requestIdentity) {
      message(
        "#video-render-message",
        "پیش‌بررسی این نسخه از Timeline لازم است؛ ابتدا «بررسی آمادگی رندر» را اجرا کنید.",
        "error"
      );
      return;
    }
    let requestKey = pendingVideoRenderRequests[requestIdentity] || null;
    const legacyRequestMatches = pendingVideoRenderKey
      && pendingVideoRenderAnalysisId === requestAnalysisId
      && (
        pendingVideoRenderIdentity === requestIdentity
        || (!pendingVideoRenderIdentity && requestIdentity === "analysis:" + requestAnalysisId)
      );
    if (!requestKey && legacyRequestMatches) {
      requestKey = pendingVideoRenderKey;
      pendingVideoRenderRequests[requestIdentity] = requestKey;
    }
    if (!requestKey) {
      if (!window.crypto || typeof window.crypto.randomUUID !== "function") {
        message("#video-render-message", "مرورگر از تولید شناسهٔ امن درخواست پشتیبانی نمی‌کند.", "error");
        return;
      }
      requestKey = window.crypto.randomUUID();
      pendingVideoRenderRequests[requestIdentity] = requestKey;
      const pendingIdentities = Object.keys(pendingVideoRenderRequests);
      while (pendingIdentities.length > 20) {
        delete pendingVideoRenderRequests[pendingIdentities.shift()];
      }
    }
    pendingVideoRenderKey = requestKey;
    pendingVideoRenderAnalysisId = requestAnalysisId;
    pendingVideoRenderIdentity = requestIdentity;
    sessionStorage.setItem("mrh_video_render_pending_key", requestKey);
    sessionStorage.setItem("mrh_video_render_pending_analysis_id", requestAnalysisId);
    sessionStorage.setItem("mrh_video_render_pending_identity", requestIdentity);
    sessionStorage.setItem("mrh_video_render_pending_requests", JSON.stringify(pendingVideoRenderRequests));
    const button = $("#video-render-submit");
    button.disabled = true;
    message(
      "#video-render-message",
      rendererDraft
        ? "در حال ثبت رندر از Timeline آماده‌شدهٔ Draft و Snapshot تغییرناپذیر…"
        : "در حال ثبت رندر از Timeline اصلی تحلیل…"
    );
    try {
      const renderEndpoint = rendererDraft
        ? "/video-intelligence/timeline-drafts/" + encodeURIComponent(rendererDraft.draft_id) + "/renders"
        : "/video-intelligence/analyses/" + encodeURIComponent(requestAnalysisId) + "/renders";
      const accepted = await api(
        renderEndpoint,
        { method: "POST", headers: { "Idempotency-Key": requestKey } }
      );
      activeVideoRenderId = accepted.render_id;
      activeVideoRenderAnalysisId = requestAnalysisId;
      activeVideoRenderIdentity = requestIdentity;
      sessionStorage.setItem("mrh_video_render_id", activeVideoRenderId);
      sessionStorage.setItem("mrh_video_render_analysis_id", activeVideoRenderAnalysisId);
      sessionStorage.setItem("mrh_video_render_identity", activeVideoRenderIdentity);
      pendingVideoRenderKey = null;
      pendingVideoRenderAnalysisId = null;
      pendingVideoRenderIdentity = null;
      sessionStorage.removeItem("mrh_video_render_pending_key");
      sessionStorage.removeItem("mrh_video_render_pending_analysis_id");
      sessionStorage.removeItem("mrh_video_render_pending_identity");
      delete pendingVideoRenderRequests[requestIdentity];
      sessionStorage.setItem("mrh_video_render_pending_requests", JSON.stringify(pendingVideoRenderRequests));
      if (currentVideoRenderIdentity() === requestIdentity) {
        renderVideoRender(accepted);
        message(
          "#video-render-message",
          accepted.created === false
            ? "درخواست قبلی بازیابی شد؛ Job تکراری ساخته نشد."
            : rendererDraft
              ? "رندر از Timeline آماده‌شدهٔ Draft ثبت شد؛ Worker باید فعال باشد."
              : "رندر از Timeline اصلی تحلیل ثبت شد؛ Beatهای Storyboard برش‌های MP4 را تغییر نمی‌دهند.",
          "success"
        );
        await refreshVideoRender();
      } else {
        syncVideoRenderTarget();
      }
    } catch (error) {
      if (currentVideoRenderIdentity() === requestIdentity) {
        message("#video-render-message", error.message + "؛ در تلاش مجدد، کلید idempotency حفظ می‌شود.", "error");
      } else {
        syncVideoRenderTarget();
      }
    } finally {
      if (activeVideoRenderId && activeVideoRenderIdentity) {
        syncVideoRenderTarget();
      } else {
        button.disabled = !canSubmitVideoRender;
      }
    }
  }

  async function cancelVideoRender() {
    if (!activeVideoRenderId) return;
    const renderTargetMatches = activeVideoRenderIdentity === currentVideoRenderIdentity();
    const confirmation = renderTargetMatches
      ? "درخواست لغو رندر ثبت شود؟ رندر در حال اجرا ممکن است پس از پایان پردازش فعلی متوقف شود."
      : "این رندر متعلق به Timeline یا نسخهٔ دیگری است. فقط همان Job قبلی لغو می‌شود؛ ادامه می‌دهید؟";
    if (!window.confirm(confirmation)) return;
    const renderId = activeVideoRenderId;
    const renderIdentity = activeVideoRenderIdentity;
    const button = $("#video-render-cancel");
    button.disabled = true;
    try {
      const result = await api(
        "/video-intelligence/renders/" + encodeURIComponent(renderId),
        { method: "DELETE" }
      );
      if (
        activeVideoRenderId !== renderId
        || activeVideoRenderIdentity !== renderIdentity
      ) {
        syncVideoRenderTarget();
        return;
      }
      renderVideoRender(result);
      await refreshVideoRender();
      if (result.cancellation_requested) {
        message(
          "#video-render-message",
          renderIdentity && renderIdentity !== currentVideoRenderIdentity()
            ? "درخواست لغو برای رندر نسخهٔ قبلی ثبت شد؛ Worker پس از مشاهدهٔ آن عملیات را نهایی می‌کند."
            : "درخواست لغو ثبت شد؛ Worker پس از مشاهدهٔ آن عملیات را نهایی می‌کند.",
          "success"
        );
      }
    } catch (error) {
      if (activeVideoRenderId === renderId && activeVideoRenderIdentity === renderIdentity) {
        message("#video-render-message", error.message, "error");
        button.disabled = false;
      }
    }
  }

  async function downloadRenderedVideo() {
    if (!activeVideoRenderAssetId) return;
    try {
      await downloadMediaAsset(activeVideoRenderAssetId, "mrhub-render.mp4");
      message("#video-render-message", "دانلود فایل MP4 آغاز شد.", "success");
    } catch (error) {
      message("#video-render-message", error.message, "error");
    }
  }

  async function refreshVideoAnalysis() {
    if (!activeVideoAnalysisId) {
      message("#video-analysis-message", "هنوز درخواست تحلیلی ثبت نشده است.", "error");
      return;
    }
    try {
      const analysis = await api(`/video-intelligence/analyses/${encodeURIComponent(activeVideoAnalysisId)}`);
      renderVideoAnalysis(analysis);
      if (activeVideoRenderId && activeVideoRenderAnalysisId === activeVideoAnalysisId) {
        await refreshVideoRender();
      } else if (activeVideoRenderId && activeVideoRenderAnalysisId !== activeVideoAnalysisId) {
        clearVideoRenderState();
      }
      const statusText = analysis.status === "completed"
        ? "تحلیل پایان یافت. وضعیت تحلیل معنایی را بررسی کنید."
        : analysis.status === "failed"
          ? `تحلیل ناموفق بود: ${analysis.error_code || "خطای نامشخص"}`
          : `وضعیت فعلی: ${analysis.status}. برای بررسی مجدد، دکمهٔ وضعیت را بزنید.`;
      message("#video-analysis-message", statusText, analysis.status === "failed" ? "error" : "success");
    } catch (error) {
      message("#video-analysis-message", error.message, "error");
    }
  }

  async function submitVideoAnalysis(event) {
    event.preventDefault();
    if (
      activeVideoRenderId
      && (!activeVideoRenderStatus || ["accepted", "running"].includes(activeVideoRenderStatus))
    ) {
      message("#video-analysis-message", "یک رندر قبلی هنوز فعال است؛ ابتدا وضعیت آن را تازه‌سازی یا لغو کنید.", "error");
      return;
    }
    const selectedIds = Array.from($("#video-analysis-assets").selectedOptions)
      .map((option) => option.value)
      .filter(Boolean);
    if (selectedIds.length < 1 || selectedIds.length > 5) {
      message("#video-analysis-message", "بین ۱ تا ۵ ویدئو انتخاب کنید.", "error");
      return;
    }
    const duration = Number($("#video-analysis-duration").value);
    if (!Number.isInteger(duration) || duration < 3 || duration > 60) {
      message("#video-analysis-message", "مدت بررسی باید عدد صحیح بین ۳ تا ۶۰ ثانیه باشد.", "error");
      return;
    }
    const payload = {
      mode: $("#video-analysis-mode").value,
      source_asset_ids: selectedIds,
      duration_seconds: duration,
      output_aspect_ratio: $("#video-analysis-aspect").value,
      include_audio_analysis: false,
    };
    const fingerprint = JSON.stringify(payload);
    if (!pendingVideoAnalysisKey || pendingVideoAnalysisFingerprint !== fingerprint) {
      if (!window.crypto || typeof window.crypto.randomUUID !== "function") {
        message("#video-analysis-message", "مرورگر از تولید شناسهٔ امن درخواست پشتیبانی نمی‌کند.", "error");
        return;
      }
      pendingVideoAnalysisKey = window.crypto.randomUUID();
      pendingVideoAnalysisFingerprint = fingerprint;
    }
    const button = $("#video-analysis-submit");
    button.disabled = true;
    message("#video-analysis-message", "در حال ثبت درخواست امن در صف Worker…");
    try {
      const accepted = await api("/video-intelligence/analyses", {
        method: "POST",
        headers: { "Idempotency-Key": pendingVideoAnalysisKey },
        body: payload,
      });
      activeVideoAnalysisId = accepted.analysis_id;
      sessionStorage.setItem("mrh_video_analysis_id", activeVideoAnalysisId);
      canSubmitVideoRender = false;
      clearVideoRenderState();
      pendingVideoAnalysisKey = null;
      pendingVideoAnalysisFingerprint = null;
      videoPromptResults = [];
      videoTimelineDrafts = [];
      activeVideoTimelineDraft = null;
      videoPromptAnalysisId = null;
      $("#video-storyboard-panel").hidden = true;
      $("#video-storyboard-beats").replaceChildren();
      $("#video-prompt-output").value = "";
      $("#video-prompt-source").replaceChildren(element("option", "پس از تکمیل تحلیل فعال می‌شود"));
      $("#video-prompt-source").disabled = true;
      $("#video-compose-prompt").disabled = true;
      $("#video-copy-prompt").disabled = true;
      $("#video-analysis-refresh").disabled = false;
      message(
        "#video-analysis-message",
        accepted.created === false ? "درخواست قبلی بازیابی شد؛ شناسهٔ تکراری ساخته نشد." : "درخواست ثبت شد. Worker باید فعال باشد تا تحلیل اجرا شود.",
        "success"
      );
      await refreshVideoAnalysis();
    } catch (error) {
      message("#video-analysis-message", `${error.message}؛ در صورت تلاش مجدد با همین ورودی، همان کلید idempotency حفظ می‌شود.`, "error");
    } finally {
      button.disabled = false;
    }
  }

  function renderSelectedVideoPrompt() {
    const assetId = $("#video-prompt-source").value;
    const selected = videoPromptResults.find((item) => item.asset_id === assetId);
    const output = $("#video-prompt-output");
    const timeline = $("#video-prompt-timeline");
    timeline.replaceChildren();
    if (!selected) {
      output.value = "";
      $("#video-copy-prompt").disabled = true;
      $("#video-storyboard-panel").hidden = true;
      return;
    }
    output.value = selected.prompt;
    $("#video-copy-prompt").disabled = !selected.prompt;
    for (const beat of selected.timeline || []) {
      const sourceTime = Number.isFinite(Number(beat.source_timestamp_seconds))
        ? "Timestamp منبع: " + Number(beat.source_timestamp_seconds).toFixed(3) + "s"
        : "Timestamp منبع تعیین نشده است.";
      timeline.append(recordCard(
        "Beat " + Number(beat.start_seconds).toFixed(2) + "s – " + Number(beat.end_seconds).toFixed(2) + "s",
        sourceTime,
        beat.confidence === undefined ? "بازهٔ زمانی Storyboard" : "Confidence: " + Number(beat.confidence).toFixed(2)
      ));
    }
    const savedDraft = activeVideoTimelineDraft && activeVideoTimelineDraft.asset_id === assetId
      ? activeVideoTimelineDraft
      : videoTimelineDrafts.find((item) => item.asset_id === assetId) || null;
    activeVideoTimelineDraft = savedDraft;
    renderVideoStoryboardDraftOptions(assetId);
    $("#video-storyboard-duration").value = String(
      savedDraft ? savedDraft.duration_seconds : selected.duration_seconds
    );
    $("#video-prompt-aspect-ratio").value = savedDraft
      ? savedDraft.aspect_ratio
      : (selected.aspect_ratio || $("#video-prompt-aspect-ratio").value);
    renderVideoStoryboardEditor(
      savedDraft ? savedDraft.beats : selected.beats,
      selected.source_timestamp_limit_seconds
    );
    $("#video-storyboard-panel").hidden = false;
    $("#video-storyboard-new").disabled = false;
    $("#video-storyboard-save").disabled = false;
    $("#video-storyboard-compose").disabled = false;
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
  }

  async function composeVideoPrompt(timelineDraft = null) {
    if (!activeVideoAnalysisId) return false;
    let composed = false;
    const button = $("#video-compose-prompt");
    button.disabled = true;
    message("#video-prompt-message", timelineDraft
      ? "در حال ساخت Prompt از نسخهٔ دقیق Storyboard ذخیره‌شده…"
      : "در حال ساخت Prompt از مشاهدات معتبر…");
    try {
      const response = await api(
        `/video-intelligence/analyses/${encodeURIComponent(activeVideoAnalysisId)}/prompts/compose`,
        {
          method: "POST",
          body: {
            aspect_ratio: $("#video-prompt-aspect-ratio").value,
            ...(timelineDraft ? {
              timeline_draft_id: timelineDraft.draft_id,
              timeline_draft_version: timelineDraft.version,
            } : {}),
          },
        }
      );
      videoPromptResults = Array.isArray(response.prompts) ? response.prompts : [];
      videoPromptAnalysisId = activeVideoAnalysisId;
      const source = $("#video-prompt-source");
      const previousAssetId = source.value;
      if (videoPromptResults.length) {
        source.replaceChildren();
        for (const item of videoPromptResults) {
          const media = mediaAssetsCache.find((asset) => asset.asset_id === item.asset_id);
          const option = element(media ? media.original_filename : item.asset_id);
          option.value = item.asset_id;
          source.append(option);
        }
        source.disabled = false;
        source.value = videoPromptResults.some((item) => item.asset_id === previousAssetId)
          ? previousAssetId
          : videoPromptResults[0].asset_id;
        renderSelectedVideoPrompt();
        try {
          await loadVideoTimelineDrafts();
        } catch (draftError) {
          message("#video-storyboard-message", "Prompt ساخته شد، اما فهرست Storyboardها تازه‌سازی نشد: " + draftError.message, "error");
        }
        message("#video-prompt-message", timelineDraft
          ? videoPromptResults.length + " Prompt ساخته شد؛ Storyboard نسخه " + timelineDraft.version + " اعمال شد و هیچ Provider اجرا نشد."
          : videoPromptResults.length + " Prompt مستقل از تحلیل ساخته شد؛ Storyboard ذخیره‌شده اعمال نشد و هیچ Provider اجرا نشد.", "success");
        composed = true;
      } else {
        message("#video-prompt-message", "تحلیل معنایی معتبر برای ساخت Prompt وجود ندارد.", "error");
      }
    } catch (error) {
      message("#video-prompt-message", error.message, "error");
      if (timelineDraft) {
        try {
          await loadVideoTimelineDrafts();
        } catch {
          // Keep the original composition error visible.
        }
      }
    } finally {
      button.disabled = false;
    }
    return composed;
  }

  async function copyVideoPrompt() {
    const value = $("#video-prompt-output").value;
    if (!value) return;
    try {
      await navigator.clipboard.writeText(value);
      message("#video-prompt-message", "Prompt کپی شد.", "success");
    } catch {
      message("#video-prompt-message", "دسترسی Clipboard در این مرورگر فعال نیست؛ متن را دستی کپی کنید.", "error");
    }
  }

  function renderVideoStoryboardDraftOptions(assetId) {
    const select = $("#video-storyboard-draft-select");
    const matching = videoTimelineDrafts.filter((draft) => draft.asset_id === assetId);
    select.replaceChildren();
    if (!matching.length) {
      const emptyOption = element("option", "برای این ویدئو Storyboard ذخیره‌شده‌ای وجود ندارد");
      emptyOption.value = "";
      select.append(emptyOption);
      select.value = "";
      select.disabled = true;
      return;
    }
    const placeholder = element("option", "Storyboard ذخیره‌شده را انتخاب کنید");
    placeholder.value = "";
    select.append(placeholder);
    for (const draft of matching) {
      const option = element("option", "نسخه " + draft.version + " · " + draft.updated_at);
      option.value = draft.draft_id;
      select.append(option);
    }
    select.disabled = videoStoryboardControlsLocked;
    if (activeVideoTimelineDraft && activeVideoTimelineDraft.asset_id === assetId) {
      select.value = activeVideoTimelineDraft.draft_id;
    } else {
      select.value = "";
    }
  }

  function renderVideoStoryboardEditor(beats, sourceTimestampLimitSeconds = 86400) {
    const container = $("#video-storyboard-beats");
    const sourceTimestampMax = Number.isFinite(Number(sourceTimestampLimitSeconds))
      ? Math.min(86400, Math.max(0, Number(sourceTimestampLimitSeconds) - 0.001))
      : 86400;
    container.replaceChildren();
    if (!Array.isArray(beats) || !beats.length) {
      renderEmpty(container, "برای شروع، Prompt فعلی را به Storyboard تبدیل کنید.");
      $("#video-storyboard-add-beat").disabled = false;
      return;
    }
    for (const [index, beat] of beats.entries()) {
      const card = element("article", undefined, "record");
      const header = element("div", undefined, "record-head");
      header.append(element("strong", "Beat " + (index + 1)));
      card.append(header);
      const grid = element("div", undefined, "form-grid");
      const addField = (labelText, fieldName, value, type, attributes = {}) => {
        const label = element("label", labelText);
        const control = document.createElement(type === "textarea" ? "textarea" : "input");
        if (type !== "textarea") control.type = type;
        control.dataset.storyboardField = fieldName;
        control.value = value === null || value === undefined ? "" : String(value);
        for (const [key, attributeValue] of Object.entries(attributes)) {
          control.setAttribute(key, String(attributeValue));
        }
        label.append(control);
        grid.append(label);
      };
      addField("شروع (ثانیه)", "start_seconds", beat.start_seconds, "number", { min: 0, max: 60, step: 0.1, required: true });
      addField("پایان (ثانیه)", "end_seconds", beat.end_seconds, "number", { min: 0, max: 60, step: 0.1, required: true });
      addField("Timestamp منبع (اختیاری)", "source_timestamp_seconds", beat.source_timestamp_seconds, "number", { min: 0, max: sourceTimestampMax, step: 0.001 });
      addField("دستور بصری Beat", "generation_instruction", beat.generation_instruction, "textarea", { maxlength: 1200, rows: 3, required: true });
      addField("انتقال به Beat بعدی", "transition_to_next", beat.transition_to_next || "clean cinematic cut", "text", { maxlength: 240 });
      card.dataset.confidence = beat.confidence === null || beat.confidence === undefined ? "" : String(beat.confidence);
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "button button-quiet";
      remove.textContent = "حذف Beat";
      remove.addEventListener("click", () => {
        card.remove();
        renumberVideoStoryboardBeats();
      });
      const actions = element("div", undefined, "button-row");
      actions.append(remove);
      card.append(grid, actions);
      container.append(card);
    }
    $("#video-storyboard-add-beat").disabled = beats.length >= 20;
  }

  function renumberVideoStoryboardBeats() {
    const cards = Array.from($("#video-storyboard-beats").querySelectorAll("article.record"));
    cards.forEach((card, index) => {
      const title = card.querySelector(".record-head strong");
      if (title) title.textContent = "Beat " + (index + 1);
    });
    $("#video-storyboard-add-beat").disabled = cards.length >= 20;
  }

  function readVideoStoryboardBeats() {
    const cards = Array.from($("#video-storyboard-beats").querySelectorAll("article.record"));
    return cards.map((card) => {
      const value = (name) => {
        const field = card.querySelector('[data-storyboard-field="' + name + '"]');
        return field ? field.value.trim() : "";
      };
      const beat = {
        start_seconds: Number(value("start_seconds")),
        end_seconds: Number(value("end_seconds")),
        generation_instruction: value("generation_instruction"),
        transition_to_next: value("transition_to_next") || "clean cinematic cut",
      };
      const sourceTimestamp = value("source_timestamp_seconds");
      beat.source_timestamp_seconds = sourceTimestamp === "" ? null : Number(sourceTimestamp);
      beat.confidence = card.dataset.confidence === "" ? null : Number(card.dataset.confidence);
      return beat;
    });
  }

  function addVideoStoryboardBeat() {
    const beats = readVideoStoryboardBeats();
    if (beats.length >= 20) {
      message("#video-storyboard-message", "حداکثر ۲۰ Beat مجاز است.", "error");
      return;
    }
    const duration = Number($("#video-storyboard-duration").value);
    const start = beats.length ? beats[beats.length - 1].end_seconds : 0;
    const end = Math.min(duration, start + 2);
    if (!Number.isFinite(duration) || end <= start) {
      message("#video-storyboard-message", "برای افزودن Beat، ابتدا مدت هدف را افزایش دهید.", "error");
      return;
    }
    beats.push({
      start_seconds: start,
      end_seconds: end,
      generation_instruction: "یک صحنهٔ اصیل با ترکیب‌بندی واضح بساز.",
      transition_to_next: "clean cinematic cut",
    });
    const selected = videoPromptResults.find((item) => item.asset_id === $("#video-prompt-source").value);
    renderVideoStoryboardEditor(
      beats,
      selected ? selected.source_timestamp_limit_seconds : 86400
    );
    message("#video-storyboard-message", "Beat جدید اضافه شد؛ برای اعمال آن Storyboard را ذخیره کنید.");
  }

  async function loadVideoTimelineDrafts() {
    if (!activeVideoAnalysisId) return;
    const response = await api(
      "/video-intelligence/analyses/" + encodeURIComponent(activeVideoAnalysisId) + "/timeline-drafts"
    );
    videoTimelineDrafts = Array.isArray(response.drafts) ? response.drafts : [];
    const assetId = $("#video-prompt-source").value;
    const existing = videoTimelineDrafts.find((draft) => draft.asset_id === assetId);
    if (existing) {
      activeVideoTimelineDraft = existing;
    } else if (
      activeVideoTimelineDraft &&
      activeVideoTimelineDraft.asset_id === assetId
    ) {
      activeVideoTimelineDraft = null;
    }
    if (assetId) renderSelectedVideoPrompt();
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
  }

  async function persistVideoStoryboardDraft() {
    const selected = videoPromptResults.find((item) => item.asset_id === $("#video-prompt-source").value);
    if (!activeVideoAnalysisId || !selected) throw new Error("ابتدا یک Prompt و ویدئوی منبع انتخاب کنید.");
    const duration = Number($("#video-storyboard-duration").value);
    const beats = readVideoStoryboardBeats();
    if (!Number.isInteger(duration) || duration < 3 || duration > 60) {
      throw new Error("مدت Storyboard باید عدد صحیح بین ۳ تا ۶۰ ثانیه باشد.");
    }
    if (!beats.length || beats.length > 20) {
      throw new Error("Storyboard باید بین ۱ تا ۲۰ Beat داشته باشد.");
    }
    const payload = {
      duration_seconds: duration,
      aspect_ratio: $("#video-prompt-aspect-ratio").value,
      beats,
    };
    const isUpdate = activeVideoTimelineDraft && activeVideoTimelineDraft.asset_id === selected.asset_id;
    if (
      isUpdate &&
      activeVideoTimelineDraft.duration_seconds === duration &&
      activeVideoTimelineDraft.aspect_ratio === payload.aspect_ratio &&
      JSON.stringify(activeVideoTimelineDraft.beats) === JSON.stringify(beats)
    ) {
      message("#video-storyboard-message", "تغییری وجود ندارد؛ همان نسخه " + activeVideoTimelineDraft.version + " حفظ شد.");
      return activeVideoTimelineDraft;
    }
    const saved = isUpdate
      ? await api("/video-intelligence/timeline-drafts/" + encodeURIComponent(activeVideoTimelineDraft.draft_id), {
          method: "PUT",
          body: { ...payload, expected_version: activeVideoTimelineDraft.version },
        })
      : await api("/video-intelligence/timeline-drafts", {
          method: "POST",
          body: { ...payload, analysis_id: activeVideoAnalysisId, asset_id: selected.asset_id },
        });
    activeVideoTimelineDraft = saved;
    syncStoryboardRenderButtons();
    videoTimelineDrafts = videoTimelineDrafts.filter((draft) => draft.draft_id !== saved.draft_id);
    videoTimelineDrafts.unshift(saved);
    renderVideoStoryboardDraftOptions(selected.asset_id);
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
    message("#video-storyboard-message", "Storyboard نسخه " + saved.version + " ذخیره شد.", "success");
    return saved;
  }

  async function saveVideoStoryboardDraft() {
    const button = $("#video-storyboard-save");
    button.disabled = true;
    try {
      await persistVideoStoryboardDraft();
    } catch (error) {
      message("#video-storyboard-message", error.message, "error");
    } finally {
      syncStoryboardRenderButtons();
    }
  }

  async function prepareSavedVideoDraftForRender(saved) {
    const prepared = await api(
      "/video-intelligence/timeline-drafts/" + encodeURIComponent(saved.draft_id) + "/prepare-render-timeline",
      { method: "POST" }
    );
    if (
      activeVideoAnalysisId === saved.analysis_id
      && $("#video-prompt-source").value === saved.asset_id
    ) {
      activeVideoTimelineDraft = prepared;
    }
    videoTimelineDrafts = videoTimelineDrafts.filter((draft) => draft.draft_id !== prepared.draft_id);
    videoTimelineDrafts.unshift(prepared);
    renderVideoStoryboardDraftOptions(prepared.asset_id);
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
    return prepared;
  }

  async function prepareVideoRenderTimeline() {
    const unlock = lockVideoStoryboardControls();
    try {
      const saved = await persistVideoStoryboardDraft();
      const prepared = await prepareSavedVideoDraftForRender(saved);
      const actual = prepared.renderer_timeline
        ? Number(prepared.renderer_timeline.actual_duration_seconds)
        : 0;
      message(
        "#video-storyboard-message",
        "Timeline برش‌مستقیم برای نسخه " + prepared.version
          + " آماده است؛ مدت واقعی خروجی " + actual.toFixed(2) + " ثانیه است.",
        "success"
      );
    } catch (error) {
      message("#video-storyboard-message", error.message, "error");
    } finally {
      unlock();
    }
  }

  async function composeVideoPromptFromStoryboard() {
    const button = $("#video-storyboard-compose");
    button.disabled = true;
    try {
      const saved = await persistVideoStoryboardDraft();
      const composed = await composeVideoPrompt(saved);
      if (composed) {
        message("#video-storyboard-message", "Prompt با Storyboard نسخه " + saved.version + " ساخته شد؛ اجرای Provider آغاز نشده است.", "success");
      }
    } catch (error) {
      message("#video-storyboard-message", error.message, "error");
    } finally {
      syncStoryboardRenderButtons();
    }
  }

  async function selectVideoStoryboardDraft() {
    const draftId = $("#video-storyboard-draft-select").value;
    const selected = videoTimelineDrafts.find((draft) => draft.draft_id === draftId);
    if (!selected) return;
    activeVideoTimelineDraft = selected;
    $("#video-storyboard-duration").value = String(selected.duration_seconds);
    $("#video-prompt-aspect-ratio").value = selected.aspect_ratio;
    const selectedPrompt = videoPromptResults.find((item) => item.asset_id === selected.asset_id);
    renderVideoStoryboardEditor(
      selected.beats,
      selectedPrompt ? selectedPrompt.source_timestamp_limit_seconds : 86400
    );
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
    message("#video-storyboard-message", "Storyboard نسخه " + selected.version + " بارگذاری شد.");
  }

  function startNewVideoStoryboard() {
    const selected = videoPromptResults.find((item) => item.asset_id === $("#video-prompt-source").value);
    if (!selected) return;
    activeVideoTimelineDraft = videoTimelineDrafts.find((draft) => draft.asset_id === selected.asset_id) || null;
    syncStoryboardRenderButtons();
    $("#video-storyboard-draft-select").value = activeVideoTimelineDraft
      ? activeVideoTimelineDraft.draft_id
      : "";
    $("#video-storyboard-duration").value = String(selected.duration_seconds);
    $("#video-prompt-aspect-ratio").value = selected.aspect_ratio || "9:16";
    renderVideoStoryboardEditor(selected.beats, selected.source_timestamp_limit_seconds);
    syncStoryboardRenderButtons();
    syncVideoRenderTarget();
    message("#video-storyboard-message", activeVideoTimelineDraft
      ? "Beatها به Prompt فعلی بازنشانی شدند؛ ذخیره، نسخهٔ موجود را با کنترل نسخه به‌روزرسانی می‌کند."
      : "نسخهٔ اولیه از Beatهای Prompt فعلی ساخته شد؛ هنوز ذخیره نشده است.");
  }

  async function handleVideoPromptSourceChange() {
    activeVideoTimelineDraft = null;
    renderSelectedVideoPrompt();
    try {
      await loadVideoTimelineDrafts();
    } catch (error) {
      message("#video-storyboard-message", error.message, "error");
    }
  }

  function updateMediaSelectAvailability() {
    const form = $("#content-draft-form");
    if (!form) return;
    const isTelegram = form.elements.platform.value === "telegram";
    const select = $("#draft-media-select");
    select.disabled = !isTelegram;
    if (!isTelegram) select.value = "";
    $("#media-attachment-help").textContent = isTelegram
      ? "فقط JPEG، PNG و MP4 تا ۲۵ مگابایت قابل پیوست‌اند؛ تغییر رسانه تأیید پیش‌نویس را باطل می‌کند."
      : "پیوست رسانه فعلاً فقط برای پیش‌نویس‌های Telegram پشتیبانی می‌شود.";
  }

  async function uploadSelectedMedia() {
    const input = $("#media-file-input");
    const file = input.files && input.files[0];
    if (!file) {
      message("#media-message", "ابتدا یک فایل انتخاب کنید.", "error");
      return;
    }
    const allowedTypes = new Set(["image/jpeg", "image/png", "video/mp4"]);
    if (!allowedTypes.has(file.type)) {
      message("#media-message", "فقط JPEG، PNG یا MP4 پذیرفته می‌شود.", "error");
      return;
    }
    if (file.size < 1 || file.size > 25_000_000) {
      message("#media-message", "اندازهٔ فایل باید بین ۱ بایت و ۲۵ مگابایت باشد.", "error");
      return;
    }
    message("#media-message", "در حال آپلود به فضای محلی…");
    const headers = new Headers({
      "Content-Type": file.type,
      "X-File-Name": file.name,
    });
    if (token) headers.set("Authorization", `Bearer ${token}`);
    try {
      const response = await fetch("/content/assets", {
        method: "POST",
        headers,
        body: file,
        cache: "no-store",
        credentials: "omit",
        redirect: "error",
      });
      let payload = null;
      try { payload = await response.json(); } catch { payload = null; }
      if (response.status === 401) endSession();
      if (!response.ok) {
        const detail = payload && payload.detail;
        throw new Error(typeof detail === "string" ? detail : `آپلود ناموفق بود (HTTP ${response.status})`);
      }
      input.value = "";
      await loadMediaAssets();
      if ($("#draft-media-select").disabled === false) {
        $("#draft-media-select").value = payload.asset_id;
      }
      message("#media-message", "رسانه در فضای محلی ذخیره شد؛ هنوز چیزی منتشر نشده است.", "success");
    } catch (error) {
      message("#media-message", error.message, "error");
    }
  }

  function readResourceReplyConfigForm() {
    const form = $("#resource-reply-config-form");
    const values = new FormData(form);
    return {
      keyword: String(values.get("keyword") || "").trim(),
      resource_url: String(values.get("resource_url") || "").trim(),
      resource_label: String(values.get("resource_label") || "").trim(),
      intro_text: String(values.get("intro_text") || "").trim(),
      include_follow: form.elements.include_follow.checked,
      follow_cta_text: String(values.get("follow_cta_text") || "").trim(),
      include_share: form.elements.include_share.checked,
      share_cta_text: String(values.get("share_cta_text") || "").trim(),
    };
  }

  function applyResourceReplyConfig(config) {
    const form = $("#resource-reply-config-form");
    for (const name of [
      "keyword", "resource_url", "resource_label", "intro_text",
      "follow_cta_text", "share_cta_text",
    ]) {
      form.elements[name].value = config[name] || "";
    }
    form.elements.include_follow.checked = Boolean(config.include_follow);
    form.elements.include_share.checked = Boolean(config.include_share);
  }

  async function loadResourceReplyConfig() {
    const config = await api("/content/resource-reply/config");
    applyResourceReplyConfig(config);
    return config;
  }

  async function saveResourceReplyConfig(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity()) return;
    const button = $("#resource-reply-save");
    button.disabled = true;
    try {
      const saved = await api("/content/resource-reply/config", {
        method: "PUT",
        body: readResourceReplyConfigForm(),
      });
      applyResourceReplyConfig(saved);
      message(
        "#resource-reply-message",
        "تنظیمات اختصاصی این حساب ذخیره شد؛ هنوز هیچ اتوماسیون یا پیامی فعال نشده است.",
        "success"
      );
    } catch (error) {
      message("#resource-reply-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function previewResourceReplyConfig() {
    const form = $("#resource-reply-config-form");
    if (!form.reportValidity()) return;
    const output = $("#resource-reply-preview");
    const button = $("#resource-reply-preview-button");
    button.disabled = true;
    output.textContent = "در حال ساخت پیش‌نمایش…";
    try {
      const result = await api("/content/resource-reply/preview", {
        method: "POST",
        body: readResourceReplyConfigForm(),
      });
      output.textContent = [
        "کلیدواژهٔ پیشنهادی برای Trigger: " + result.keyword,
        "ارسال لینک بدون شرط تعامل: " + (result.resource_delivery_unconditional ? "بله" : "خیر"),
        "وضعیت اتوماسیون زنده: " + (result.automation_active ? "فعال" : "غیرفعال"),
        "",
        result.reply,
      ].join("\n");
      message("#resource-reply-message", "پیش‌نمایش ساخته شد؛ هیچ پیامی ارسال نشده است.", "success");
    } catch (error) {
      output.textContent = error.message;
      message("#resource-reply-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function loadContentDrafts() {
    const response = await api("/content/drafts?limit=100");
    renderRecords("#content-draft-list", response.drafts, (draft) => {
      const card = recordCard(
        draft.title,
        draft.body,
        `${draft.platform} · ${draft.content_type} · ${draft.status} · نسخه ${draft.version}${draft.media_asset_id ? " · دارای رسانه" : ""}`
      );
      const actions = element("div", undefined, "button-row");
      if (["video_brief", "reel_script", "reel"].includes(draft.content_type)) {
        actions.append(actionButton("خروجی OpenMontage", async () => {
          try {
            await downloadOpenMontageHandoff(
              draft.draft_id,
              draft.title || "video"
            );
            message("#workspace-message", "بستهٔ تحویل OpenMontage آماده شد.", "success");
          } catch (error) {
            message("#workspace-message", error.message, "error");
          }
        }));
      }
      if (draft.status === "draft") {
        actions.append(actionButton("تأیید پیش‌نویس", async () => {
          try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}/approve`, { method: "POST" }); await loadContentDrafts(); }
          catch (error) { message("#workspace-message", error.message, "error"); }
        }));
        actions.append(actionButton("بایگانی", async () => {
          try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}/archive`, { method: "POST" }); await loadContentDrafts(); }
          catch (error) { message("#workspace-message", error.message, "error"); }
        }));
      } else if (draft.status === "approved") {
        actions.append(actionButton("لغو تأیید", async () => {
          try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}/revoke-approval`, { method: "POST" }); await loadContentDrafts(); }
          catch (error) { message("#workspace-message", error.message, "error"); }
        }));
        actions.append(actionButton("بایگانی", async () => {
          try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}/archive`, { method: "POST" }); await loadContentDrafts(); }
          catch (error) { message("#workspace-message", error.message, "error"); }
        }));
      } else {
        actions.append(actionButton("بازگردانی", async () => {
          try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}/restore`, { method: "POST" }); await loadContentDrafts(); }
          catch (error) { message("#workspace-message", error.message, "error"); }
        }));
      }
      actions.append(deleteButton("حذف", async () => {
        if (!window.confirm("این پیش‌نویس و تاریخچهٔ آن حذف شوند؟")) return;
        try { await api(`/content/drafts/${encodeURIComponent(draft.draft_id)}`, { method: "DELETE" }); await loadContentDrafts(); }
        catch (error) { message("#workspace-message", error.message, "error"); }
      }));
      card.append(actions);
      return card;
    }, "هنوز پیش‌نویسی ثبت نشده است.");
  }

  const MEMORY_STAGE_LABELS = {
    working: "موقت",
    lesson_candidate: "پیشنهاد یادگیری",
    retained: "پایدار",
  };

  function updateMemoryRetentionLimit() {
    const stage = $("#memory-form").elements.memory_stage.value;
    const input = $("#memory-form").elements.retention_days;
    const help = $("#memory-retention-help");
    if (stage === "retained") {
      input.disabled = true;
      help.textContent = "حافظهٔ پایدار بدون تاریخ انقضا ذخیره می‌شود؛ مالک مسئول بازبینی و حذف آن است.";
      return;
    }
    input.disabled = false;
    const limit = stage === "working" ? 7 : 30;
    input.max = String(limit);
    if (!Number.isInteger(Number(input.value)) || Number(input.value) < 1 || Number(input.value) > limit) {
      input.value = String(limit === 7 ? 7 : 30);
    }
    help.textContent = stage === "working"
      ? "یادداشت موقت باید حداکثر تا ۷ روز منقضی شود."
      : "پیشنهاد یادگیری تا حداکثر ۳۰ روز در صف بازبینی مالک باقی می‌ماند و خودکار به حافظهٔ پایدار تبدیل نمی‌شود.";
  }

  async function loadMemory() {
    const response = await api("/memory?limit=100");
    renderRecords("#memory-results", response.entries, (item) => {
      const stage = MEMORY_STAGE_LABELS[item.memory_stage] || "نامشخص";
      const expiry = item.expires_at ? "انقضا: " + item.expires_at : "بدون انقضا";
      const card = recordCard(
        item.category,
        item.content,
        `${stage} · ${item.verification_status} · ${expiry} · ${item.provenance} · ${item.memory_id}`
      );
      if (item.memory_stage === "lesson_candidate") {
        card.append(actionButton("تأیید و نگه‌داری پایدار", async () => {
          if (!window.confirm("این پیشنهاد را بررسی کرده‌اید و می‌خواهید آن را به حافظهٔ پایدارِ تأییدشده تبدیل کنید؟")) return;
          try {
            await api(`/memory/${encodeURIComponent(item.memory_id)}`, {
              method: "PATCH",
              body: { memory_stage: "retained", expires_at: null, verification_status: "user_approved" },
            });
            await loadMemory();
            message("#workspace-message", "پیشنهاد با تأیید صریح مالک به حافظهٔ پایدار منتقل شد.", "success");
          } catch (error) { message("#workspace-message", error.message, "error"); }
        }));
      }
      card.append(deleteButton("حذف", async () => {
        if (!window.confirm("این یادداشت حذف شود؟")) return;
        try { await api(`/memory/${encodeURIComponent(item.memory_id)}`, { method: "DELETE" }); await loadMemory(); }
        catch (error) { message("#workspace-message", error.message, "error"); }
      }));
      return card;
    }, "حافظه خالی است.");
  }

  async function loadKnowledge() {
    const response = await api("/knowledge/documents?limit=100");
    renderRecords("#knowledge-results", response.documents, (item) => {
      const card = recordCard(item.title, `منبع: ${item.source_ref}`, `${item.chunk_count} قطعه · ${item.trust_classification} · SHA-256 ${item.content_hash}`);
      card.append(deleteButton("حذف سند", async () => {
        if (!window.confirm("سند و همهٔ قطعات نمایه‌شدهٔ آن حذف شوند؟")) return;
        try { await api(`/knowledge/documents/${encodeURIComponent(item.document_id)}`, { method: "DELETE" }); await loadKnowledge(); }
        catch (error) { message("#workspace-message", error.message, "error"); }
      }));
      return card;
    }, "هنوز سندی ثبت نشده است.");
  }


  const researchDomainLabels = Object.create(null);

  function researchField(labelText, tagName, name, attributes = {}) {
    const label = element("label", labelText);
    const control = element(tagName);
    control.name = name;
    for (const [key, value] of Object.entries(attributes)) {
      if (key === "text") control.textContent = value;
      else if (key === "value") control.value = value;
      else control.setAttribute(key, String(value));
    }
    label.append(control);
    return { label, control };
  }

  async function loadResearchDomains() {
    const result = await api("/platform/domains");
    const selects = document.querySelectorAll(
      "#research-opportunity-form select[name='domain_id'], #research-feedback-form select[name='domain_id']"
    );
    for (const domain of result.domains || []) {
      researchDomainLabels[domain.domain_id] = domain.name;
    }
    for (const select of selects) {
      const previous = select.value;
      select.replaceChildren();
      for (const domain of result.domains || []) {
        const option = element("option", domain.name);
        option.value = domain.domain_id;
        select.append(option);
      }
      if (previous) select.value = previous;
    }
  }

  async function transitionResearchOpportunity(item, nextStatus, scores = {}) {
    try {
      await api("/research/opportunities/" + encodeURIComponent(item.opportunity_id), {
        method: "PATCH",
        body: { status: nextStatus, ...scores },
      });
      await loadResearch();
      message("#research-message", "وضعیت فرصت به‌روزرسانی شد.", "success");
    } catch (error) {
      message("#research-message", error.message, "error");
    }
  }

  function renderResearchOpportunity(item) {
    const card = recordCard(
      item.title,
      item.problem_statement,
      [
        researchDomainLabels[item.domain_id] || item.domain_id,
        "وضعیت: " + item.status,
        "شواهد: " + item.evidence_count,
        "امتیاز: " + (item.priority_score === null ? "ثبت نشده" : item.priority_score + "/100"),
      ].join(" · ")
    );

    const evidenceForm = element("form", undefined, "stack-form research-card");
    evidenceForm.append(element("strong", "افزودن شاهد عمومی"));
    const sourceType = researchField("نوع منبع", "select", "source_type");
    for (const [value, label] of [
      ["public_discussion", "گفت‌وگوی عمومی"],
      ["community_forum", "انجمن عمومی"],
      ["app_review", "نظر/بررسی اپلیکیشن"],
      ["research_report", "گزارش پژوهشی"],
      ["support_request", "درخواست پشتیبانی"],
      ["other", "سایر"],
    ]) {
      const option = element("option", label);
      option.value = value;
      sourceType.control.append(option);
    }
    const sourceUrl = researchField("نشانی HTTPS منبع", "input", "source_url", { required: true, maxlength: 2048, type: "url" });
    const sourceLabel = researchField("نام منبع", "input", "source_label", { required: true, maxlength: 120 });
    const publisherGroup = researchField("گروه ناشر/شبکه (اختیاری؛ پیش‌فرض hostname)", "input", "publisher_group", { maxlength: 120 });
    const independenceBasis = researchField("دلیل مستقل‌بودن این منبع از سایر شواهد (برای اعتبارسنجی الزامی)", "textarea", "independence_basis", { maxlength: 1000, rows: 2 });
    const publishedAt = researchField("تاریخ انتشار منبع (برای اعتبارسنجی لازم است)", "input", "published_at", { type: "datetime-local" });
    const summary = researchField("خلاصه مشاهده (بدون اطلاعات هویتی)", "textarea", "observation_summary", { required: true, maxlength: 2000, rows: 2 });
    const signal = researchField("قدرت سیگنال", "select", "signal_strength");
    for (const [value, label] of [["low", "کم"], ["medium", "متوسط"], ["high", "زیاد"]]) {
      const option = element("option", label);
      option.value = value;
      signal.control.append(option);
    }
    evidenceForm.append(sourceType.label, sourceUrl.label, sourceLabel.label, publisherGroup.label, publishedAt.label, independenceBasis.label, summary.label, signal.label);
    const evidenceSubmit = element("button", "ثبت شاهد", "button button-secondary");
    evidenceSubmit.type = "submit";
    evidenceForm.append(evidenceSubmit);
    evidenceForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const values = new FormData(evidenceForm);
      try {
        await api("/research/opportunities/" + encodeURIComponent(item.opportunity_id) + "/evidence", {
          method: "POST",
          body: {
            source_type: values.get("source_type"),
            source_url: values.get("source_url"),
            source_label: values.get("source_label"),
            publisher_group: values.get("publisher_group") || null,
            independence_basis: values.get("independence_basis") || null,
            published_at: values.get("published_at") ? new Date(values.get("published_at")).toISOString() : null,
            observation_summary: values.get("observation_summary"),
            signal_strength: values.get("signal_strength"),
          },
        });
        await loadResearch();
        message("#research-message", "شاهد ثبت شد؛ هنوز باید استقلال و کیفیت منبع بررسی شود.", "success");
      } catch (error) {
        message("#research-message", error.message, "error");
      }
    });
    card.append(evidenceForm);

    const evidenceDetails = element("div", undefined, "record-list");
    const evidenceDetailsButton = actionButton("نمایش جزئیات، تازگی و استفادهٔ مجدد شواهد", async () => {
      try {
        const detail = await api("/research/opportunities/" + encodeURIComponent(item.opportunity_id));
        const freshnessLabels = {
          current: "تازه",
          stale: "قدیمی",
          unknown: "تاریخ انتشار نامشخص",
          future: "تاریخ انتشار نامعتبر",
        };
        evidenceDetails.replaceChildren();
        for (const evidence of detail.evidence || []) {
          const age = evidence.age_days === null ? "سن نامشخص" : evidence.age_days + " روز";
          const reuse = evidence.source_usage_count > 1
            ? "استفاده در " + evidence.source_usage_count + " فرصت"
            : "فقط در همین فرصت";
          const evidenceCard = recordCard(
            evidence.source_label + " · " + evidence.publisher_group,
            evidence.observation_summary + (evidence.independence_basis ? " · دلیل استقلال: " + evidence.independence_basis : ""),
            evidence.hostname + " · " + (freshnessLabels[evidence.freshness_status] || evidence.freshness_status) + " · " + age + " · " + reuse + " · اولین ثبت " + evidence.source_first_captured_at + " · آخرین ثبت " + evidence.source_last_captured_at
          );
          evidenceDetails.append(evidenceCard);
          const independenceForm = element("form", undefined, "research-card stack-form");
          const independenceField = researchField(
            "دلیل استقلال منبع از سایر شواهد",
            "textarea",
            "independence_basis",
            { required: true, maxlength: 1000, rows: 2 }
          );
          independenceField.control.value = evidence.independence_basis || "";
          independenceForm.append(independenceField.label);
          const independenceSubmit = element("button", "ثبت/به‌روزرسانی دلیل استقلال", "button button-secondary");
          independenceSubmit.type = "submit";
          independenceForm.append(independenceSubmit);
          independenceForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            try {
              await api(
                "/research/opportunities/" + encodeURIComponent(item.opportunity_id)
                  + "/evidence/" + encodeURIComponent(evidence.evidence_id) + "/independence",
                {
                  method: "PATCH",
                  body: { independence_basis: independenceField.control.value },
                }
              );
              await loadResearch();
              message("#research-message", "دلیل استقلال منبع ذخیره شد.", "success");
            } catch (error) {
              message("#research-message", error.message, "error");
            }
          });
          evidenceDetails.append(independenceForm);
        }
        if (!evidenceDetails.childElementCount) {
          renderEmpty(evidenceDetails, "هنوز شاهدی برای این فرصت ثبت نشده است.");
        }
      } catch (error) {
        message("#research-message", error.message, "error");
      }
    });
    card.append(evidenceDetailsButton, evidenceDetails);

    if (item.status === "new" || item.status === "validating") {
      const next = item.status === "new" ? "validating" : "validated";
      card.append(actionButton(
        item.status === "new" ? "شروع اعتبارسنجی" : "تأیید نیاز (منابع تازه از میزبان‌ها و گروه‌های ناشر متفاوت)",
        () => transitionResearchOpportunity(item, next)
      ));
    } else if (item.status === "validated") {
      const scoreForm = element("form", undefined, "research-card stack-form");
      scoreForm.append(element("strong", "امتیازدهی اولویت"));
      const fields = {};
      for (const [name, labelText] of [
        ["impact_score", "تأثیر"], ["frequency_score", "فراوانی"], ["feasibility_score", "امکان‌پذیری"],
      ]) {
        const field = researchField(labelText + " (۱ تا ۵)", "input", name, {
          type: "number", min: 1, max: 5, required: true,
        });
        fields[name] = field.control;
        scoreForm.append(field.label);
      }
      const submit = element("button", "ثبت امتیاز و اولویت‌بندی", "button button-secondary");
      submit.type = "submit";
      scoreForm.append(submit);
      scoreForm.addEventListener("submit", (event) => {
        event.preventDefault();
        transitionResearchOpportunity(item, "prioritized", {
          impact_score: Number(fields.impact_score.value),
          frequency_score: Number(fields.frequency_score.value),
          feasibility_score: Number(fields.feasibility_score.value),
        });
      });
      card.append(scoreForm);
    } else if (item.status === "prioritized") {
      card.append(actionButton("شروع اجرای راه‌حل", () => transitionResearchOpportunity(item, "in_progress")));
    }
    const outcomeButton = actionButton("انتخاب برای سنجش نتیجه", () => {
      const select = $("#research-outcome-form").elements.opportunity_id;
      select.value = item.opportunity_id;
      loadResearchOutcomes(item.opportunity_id);
      $("#research-outcome-form").scrollIntoView({ behavior: "smooth", block: "center" });
    });
    card.append(outcomeButton);
    return card;
  }

  async function loadResearchOutcomes(opportunityId) {
    if (!opportunityId) {
      renderEmpty($("#research-outcome-list"), "فرصتی برای سنجش انتخاب نشده است.");
      return;
    }
    try {
      const result = await api("/research/opportunities/" + encodeURIComponent(opportunityId) + "/outcomes");
      renderRecords("#research-outcome-list", result.items, (item) => recordCard(
        item.metric_name,
        String(item.baseline_value) + " → " + String(item.observed_value) + " " + item.unit,
        "نمونه: " + item.sample_size + " · " + item.period_start + " تا " + item.period_end
      ), "هنوز نتیجه‌ای برای این فرصت ثبت نشده است.");
    } catch (error) {
      message("#research-message", error.message, "error");
    }
  }

  async function loadResearch() {
    await loadResearchDomains();
    const [opportunities, feedback] = await Promise.all([
      api("/research/opportunities?limit=100"),
      api("/research/feedback/entries?limit=100"),
    ]);
    const opportunitySelect = $("#research-outcome-form").elements.opportunity_id;
    const selectedOpportunity = opportunitySelect.value;
    opportunitySelect.replaceChildren(element("option", "انتخاب فرصت"));
    for (const item of opportunities.items || []) {
      const option = element("option", item.title);
      option.value = item.opportunity_id;
      opportunitySelect.append(option);
    }
    if (selectedOpportunity) opportunitySelect.value = selectedOpportunity;
    renderRecords("#research-opportunity-list", opportunities.items, renderResearchOpportunity, "هنوز فرصتی ثبت نشده است.");

    renderRecords("#research-feedback-list", feedback.items, (item) => {
      const card = recordCard(
        item.audience_segment + " · " + (researchDomainLabels[item.domain_id] || item.domain_id),
        item.need_summary,
        "وضعیت: " + item.status + " · " + (item.current_workaround || "راهکار فعلی ثبت نشده")
      );
      if (item.status === "new") {
        card.append(actionButton("علامت‌گذاری به‌عنوان بررسی‌شده", async () => {
          try {
            await api("/research/feedback/" + encodeURIComponent(item.feedback_id), {
              method: "PATCH", body: { status: "reviewed" },
            });
            await loadResearch();
          } catch (error) { message("#research-message", error.message, "error"); }
        }));
      }
      card.append(deleteButton("حذف بازخورد", async () => {
        if (!window.confirm("این بازخورد حذف شود؟")) return;
        try {
          await api("/research/feedback/" + encodeURIComponent(item.feedback_id), { method: "DELETE" });
          await loadResearch();
        } catch (error) { message("#research-message", error.message, "error"); }
      }));
      return card;
    }, "هنوز بازخوردی ثبت نشده است.");
    if (selectedOpportunity) await loadResearchOutcomes(selectedOpportunity);
  }

  async function submitResearchOpportunity(event) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    try {
      await api("/research/opportunities", {
        method: "POST",
        body: {
          domain_id: values.get("domain_id"),
          title: values.get("title"),
          problem_statement: values.get("problem_statement"),
          audience: values.get("audience"),
          solution_hypothesis: values.get("solution_hypothesis") || "",
        },
      });
      event.currentTarget.reset();
      await loadResearch();
      message("#research-message", "فرصت ثبت شد و در وضعیت «جدید» قرار گرفت.", "success");
    } catch (error) { message("#research-message", error.message, "error"); }
  }

  async function submitResearchFeedback(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    try {
      await api("/research/feedback", {
        method: "POST",
        body: {
          domain_id: values.get("domain_id"),
          audience_segment: values.get("audience_segment"),
          need_summary: values.get("need_summary"),
          current_workaround: values.get("current_workaround") || "",
          impact_score: values.get("impact_score") ? Number(values.get("impact_score")) : null,
          frequency_score: values.get("frequency_score") ? Number(values.get("frequency_score")) : null,
          consent_to_research: form.elements.consent_to_research.checked,
        },
      });
      form.reset();
      await loadResearch();
      message("#research-message", "بازخورد با رضایت ثبت شد.", "success");
    } catch (error) { message("#research-message", error.message, "error"); }
  }

  async function submitResearchOutcome(event) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const start = String(values.get("period_start") || "");
    const end = String(values.get("period_end") || "");
    try {
      await api("/research/opportunities/" + encodeURIComponent(values.get("opportunity_id")) + "/outcomes", {
        method: "POST",
        body: {
          metric_name: values.get("metric_name"),
          baseline_value: Number(values.get("baseline_value")),
          observed_value: Number(values.get("observed_value")),
          unit: values.get("unit"),
          sample_size: Number(values.get("sample_size")),
          period_start: start + "T00:00:00+00:00",
          period_end: end + "T23:59:59+00:00",
          notes: values.get("notes") || "",
        },
      });
      await loadResearchOutcomes(String(values.get("opportunity_id")));
      message("#research-message", "اندازه‌گیری ثبت شد؛ این داده به‌تنهایی اثبات رابطه علّی نیست.", "success");
    } catch (error) { message("#research-message", error.message, "error"); }
  }


  async function submitResearchDiscovery(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const query = String(values.get("query") || "").trim();
    const source = String(values.get("source") || "hacker_news");
    const site = String(values.get("site") || "superuser");
    const params = new URLSearchParams({ query, source, site, limit: "10" });
    const container = $("#research-discovery-results");
    renderEmpty(container, "در حال جست‌وجو در منبع عمومی…");
    try {
      const result = await api("/research/discovery/search?" + params.toString());
      renderRecords("#research-discovery-results", result.items, (item) => {
        const card = recordCard(
          item.title,
          item.summary,
          [
            item.source_label,
            item.published_at || "تاریخ نامشخص",
            item.score === null ? "" : "امتیاز: " + item.score,
            item.discussion_count === null ? "" : "پاسخ/نظر: " + item.discussion_count,
          ].filter(Boolean).join(" · ")
        );
        const link = element("a", "بازکردن منبع اصلی");
        link.href = item.source_url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        card.append(link);
        card.append(element("small", "برای افزودن به شواهد، منبع را بررسی کنید و خلاصه مشاهده مستقل خودتان را در فرم فرصت ثبت کنید."));
        return card;
      }, "برای این عبارت نتیجه‌ای پیدا نشد.");
      message(
        "#research-message",
        "تعداد " + result.count + " سرنخ پیدا شد؛ نتیجه‌ها هنوز شاهد تأییدشده نیستند.",
        "success"
      );
    } catch (error) {
      renderEmpty(container, "جست‌وجو ناموفق بود: " + error.message);
      message("#research-message", error.message, "error");
    }
  }

  function updateResearchDiscoverySource() {
    const isStack = $("#research-discovery-form").elements.source.value === "stack_exchange";
    $("#research-discovery-site-wrap").hidden = !isStack;
  }

  async function loadVideoGenerationProviders() {
    const container = $("#video-generation-providers-list");
    const refreshButton = $("#video-generation-providers-refresh");
    refreshButton.disabled = true;
    try {
      const payload = await api("/video-intelligence/generation/providers");
      const providers = Array.isArray(payload.providers) ? payload.providers : [];
      videoGenerationProviders = providers;
      const providerSelect = $("#video-generation-provider-select");
      const previousProvider = providerSelect.value;
      providerSelect.replaceChildren();
      const placeholder = element("option", providers.length ? "Provider را انتخاب کنید" : "هیچ Providerی پیکربندی نشده است");
      placeholder.value = "";
      providerSelect.append(placeholder);
      for (const provider of providers) {
        const option = element("option", (provider.provider || "Provider") + " / " + (provider.model || "مدل نامشخص") + (provider.local === true ? " · محلی" : " · راه‌دور"));
        option.value = provider.provider + "::" + provider.model;
        providerSelect.append(option);
      }
      if (providers.some((provider) => provider.provider + "::" + provider.model === previousProvider)) {
        providerSelect.value = previousProvider;
      }
      $("#video-generation-submit-button").disabled = providers.length === 0;
      const unavailable = payload.generation_available === false
        || payload.reason_code === "provider_unavailable"
        || providers.length === 0;
      container.replaceChildren();
      for (const provider of providers) {
        const card = element("article", undefined, "record");
        card.append(element("strong", (provider.provider || "Provider") + " / " + (provider.model || "مدل نامشخص")));
        const details = [
          provider.local === true ? "محلی" : "راه‌دور",
          "نسبت‌ها: " + (Array.isArray(provider.supported_aspect_ratios) ? provider.supported_aspect_ratios.join("، ") : "نامشخص"),
          "حداکثر مدت: " + (Number.isInteger(provider.max_duration_seconds) ? provider.max_duration_seconds + " ثانیه" : "نامشخص"),
          "حداکثر وضوح: " + (provider.max_resolution || "نامشخص"),
        ];
        card.append(element("p", details.join(" · "), "muted"));
        container.append(card);
      }
      if (unavailable) {
        container.replaceChildren();
        renderEmpty(container, "هیچ Provider تولید ویدئویی ثبت نشده است. تولید هوش مصنوعی در این نصب در دسترس نیست؛ رندر محلیِ برش‌مستقیم قابلیت جداگانه‌ای است.");
        message("#video-generation-providers-message", "Provider در دسترس نیست؛ هیچ Job یا درخواست خارجی اجرا نشده است.", "");
      } else {
        message("#video-generation-providers-message", providers.length + " Provider صریحاً پیکربندی‌شده شناسایی شد. این بررسی فقط کاتالوگ را خوانده است؛ هیچ Job آغاز نشده است.", "success");
      }
    } catch (error) {
      container.replaceChildren();
      renderEmpty(container, "فهرست Providerها قابل دریافت نیست.");
      message("#video-generation-providers-message", error.message, "error");
    } finally {
      refreshButton.disabled = false;
    }
  }

  async function previewVideoGenerationRoute(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const submitButton = form.querySelector('button[type="submit"]');
    const container = $("#video-generation-route-preview-result");
    const values = new FormData(form);
    const durationSeconds = Number(values.get("duration_seconds"));
    const maxRemoteCost = Number(values.get("max_remote_cost_usd"));
    if (!Number.isInteger(durationSeconds) || durationSeconds < 3 || durationSeconds > 60
      || !Number.isFinite(maxRemoteCost) || maxRemoteCost < 0 || maxRemoteCost > 10000) {
      message("#video-generation-route-preview-message", "مدت یا سقف هزینه معتبر نیست.", "error");
      return;
    }

    const request = {
      duration_seconds: durationSeconds,
      aspect_ratio: String(values.get("aspect_ratio") || ""),
      resolution: String(values.get("resolution") || ""),
      remote_processing_approved: values.get("remote_processing_approved") === "on",
      remote_spend_approved: values.get("remote_spend_approved") === "on",
      max_remote_cost_usd: maxRemoteCost,
    };
    submitButton.disabled = true;
    container.replaceChildren();
    message("#video-generation-route-preview-message", "در حال محاسبهٔ مسیر؛ هیچ Jobی آغاز نمی‌شود…");
    try {
      const result = await api("/video-intelligence/generation/route-preview", {
        method: "POST",
        body: request,
      });
      const decision = result && result.decision && typeof result.decision === "object"
        ? result.decision
        : {};
      const reasons = {
        selected_local: "مسیر محلی با ظرفیت اندازه‌گیری‌شده سازگار است.",
        selected_hosted: "مسیر راه‌دور با رضایت‌ها و سقف هزینه سازگار است.",
        no_compatible_provider: "هیچ Provider سازگاری ثبت نشده است.",
        local_capacity_unknown: "ظرفیت محلی قابل تأیید نیست؛ مسیر محلی مسدود شد.",
        local_capacity_insufficient: "ظرفیت محلی برای این درخواست کافی نیست.",
        remote_consent_required: "برای بررسی مسیر راه‌دور، هر دو رضایت پردازش و هزینه لازم‌اند.",
        remote_cost_unknown: "هزینهٔ Provider راه‌دور قابل برآورد نیست.",
        remote_budget_exceeded: "هزینهٔ برآوردشده از سقف تعیین‌شده بیشتر است.",
      };
      const routeLabels = { local: "محلی", hosted: "راه‌دور" };
      const details = [];
      if (decision.route) details.push("مسیر: " + (routeLabels[decision.route] || decision.route));
      if (decision.provider) details.push("Provider: " + decision.provider);
      if (decision.model) details.push("مدل: " + decision.model);
      if (Number.isFinite(decision.estimated_cost_usd)) {
        details.push("برآورد هزینه: " + decision.estimated_cost_usd.toFixed(2) + " USD");
      }
      if (Number.isInteger(result && result.providers_considered)) {
        details.push("Providerهای بررسی‌شده: " + result.providers_considered);
      }
      const card = recordCard(
        decision.selected === true ? "مسیر قابل انتخاب" : "مسیر قابل انتخاب نیست",
        reasons[decision.reason] || "دلیل تصمیم در دسترس نیست.",
        details.join(" · ") || "Provider سازگاری برای این درخواست پیدا نشد."
      );
      const previewOnly = result.execution === "not_started"
        && result.provider_submission_started === false
        && result.generation_approval_required === true;
      card.append(element(
        "p",
        previewOnly
          ? "این فقط پیش‌نمایش است؛ هیچ Provider، Job یا هزینه‌ای فعال نشده است. اجرای واقعی به انتخاب و تأیید جداگانه نیاز دارد."
          : "پاسخ سرور با قرارداد پیش‌نمایشِ بدون اجرا سازگار نیست؛ این نتیجه را مجوز اجرا تلقی نکنید.",
        "muted"
      ));
      container.replaceChildren(card);
      message(
        "#video-generation-route-preview-message",
        previewOnly
          ? "پیش‌نمایش مسیر تکمیل شد؛ هیچ Job یا درخواست تولیدی آغاز نشد."
          : "پاسخ پیش‌نمایش قابل تأیید نیست.",
        previewOnly ? "success" : "error"
      );
    } catch (error) {
      container.replaceChildren();
      message("#video-generation-route-preview-message", error.message, "error");
    } finally {
      submitButton.disabled = false;
    }
  }

  function renderVideoGenerationHistory() {
    const container = $("#video-generation-history-list");
    const labels = {
      prepared: "آماده برای تأیید",
      queued: "در صف تأیید یا اجرا",
      submitting: "در حال ارسال به Provider",
      running: "در حال اجرا",
      unknown_outcome: "نتیجه نامشخص؛ نیازمند تطبیق",
      succeeded: "با موفقیت تکمیل شد",
      failed: "ناموفق",
      cancelled: "لغوشده",
    };
    renderRecords(
      "#video-generation-history-list",
      videoGenerationHistoryItems,
      (job) => {
        const card = recordCard(
          (job.provider || "Provider") + " / " + (job.model || "مدل نامشخص"),
          job.cancellation_requested
            ? (labels[job.status] || "وضعیت نامشخص") + " · لغو در حال پیگیری"
            : (labels[job.status] || "وضعیت نامشخص"),
          [
            "Job: " + job.generation_id,
            "تحلیل منبع: " + job.source_analysis_id,
            Number.isInteger(job.progress_percent)
              ? "پیشرفت: " + job.progress_percent + "%"
              : null,
            job.output_width && job.output_height
              ? "ابعاد خروجی: " + job.output_width + "×" + job.output_height
              : null,
            job.output_bytes ? "حجم خروجی: " + job.output_bytes + " بایت" : null,
            job.error_code ? "کد نتیجه: " + job.error_code : null,
            job.created_at
              ? "ایجاد: " + (
                Number.isNaN(new Date(job.created_at).getTime())
                  ? job.created_at
                  : new Date(job.created_at).toLocaleString("fa-IR")
              )
              : null,
          ].filter(Boolean).join(" · ")
        );
        if (job.approval_pending === true && job.task_id) {
          card.append(actionButton("تأیید صریح ارسال به Provider", async () => {
            const provider = videoGenerationProviders.find(
              (item) => item.provider === job.provider && item.model === job.model
            );
            const remote = provider ? provider.local !== true : true;
            const confirmation = remote
              ? "با تأیید این اقدام، Prompt برای Provider راه‌دور انتخاب‌شده ارسال می‌شود و ممکن است هزینه ایجاد شود. رضایت پردازش و سقف هزینهٔ درخواست ثبت شده است. ادامه می‌دهید؟"
              : "با تأیید این اقدام، درخواست به Provider محلی انتخاب‌شده ارسال می‌شود. ادامه می‌دهید؟";
            if (!window.confirm(confirmation)) return;
            const buttons = card.querySelectorAll("button");
            buttons.forEach((button) => { button.disabled = true; });
            try {
              await api("/tasks/" + encodeURIComponent(job.task_id) + "/approval", {
                method: "POST",
                body: {
                  decision: "approved",
                  reason: remote
                    ? "Owner explicitly approved selected remote provider with request-scoped processing and spend consent."
                    : "Owner explicitly approved selected local provider.",
                },
              });
              await loadVideoGenerationHistory();
              message("#video-generation-history-message", "تأیید مالک ثبت شد؛ Worker اکنون می‌تواند Job را طبق کنترل‌های امنیتی اجرا کند.", "success");
            } catch (error) {
              await loadVideoGenerationHistory();
              message("#video-generation-history-message", error.message, "error");
            }
          }));
        }
        if (["prepared", "queued"].includes(job.status) && !job.cancellation_requested) {
          card.append(actionButton("لغو درخواست", async () => {
            if (!window.confirm("درخواست تولیدی که هنوز به Provider ارسال نشده لغو شود؟")) return;
            const buttons = card.querySelectorAll("button");
            buttons.forEach((button) => { button.disabled = true; });
            try {
              await api(
                "/video-intelligence/generations/" + encodeURIComponent(job.generation_id),
                { method: "DELETE" }
              );
              await loadVideoGenerationHistory();
              message(
                "#video-generation-history-message",
                "درخواست در صف لغو شد و تاریخچه بروزرسانی شد.",
                "success"
              );
            } catch (error) {
              await loadVideoGenerationHistory();
              message("#video-generation-history-message", error.message, "error");
            }
          }));
        } else if (
          ["submitting", "unknown_outcome", "running"].includes(job.status) ||
          (job.status === "queued" && job.cancellation_requested)
        ) {
          card.append(actionButton(
            job.cancellation_requested ? "تلاش دوباره برای لغو" : "درخواست لغو",
            async () => {
              const confirmation = job.status === "queued"
                ? "درخواست لغو پیش از ارسال به Provider به Worker اعلام شود؟ اگر ارسال شروع شده باشد، لغو فقط پس از تأیید Provider نهایی می‌شود."
                : job.cancellation_requested
                  ? "درخواست لغو دوباره به Provider ارسال شود؟ نتیجه فقط پس از تأیید Worker نهایی می‌شود."
                  : "از Provider درخواست لغو شود؟ تا تأیید وضعیت نهایی، ممکن است پردازش بیرونی همچنان ادامه داشته باشد.";
              if (!window.confirm(confirmation)) return;
              const buttons = card.querySelectorAll("button");
              buttons.forEach((button) => { button.disabled = true; });
              try {
                const result = await api(
                  "/video-intelligence/generations/" + encodeURIComponent(job.generation_id),
                  { method: "DELETE" }
                );
                await loadVideoGenerationHistory();
                message(
                  "#video-generation-history-message",
                  result.status === "cancelled"
                    ? "لغو پیش از ارسال به Provider تأیید شد."
                    : result.status === "queued"
                      ? "درخواست لغو به Worker اعلام شد؛ پیش از ارسال به Provider متوقف خواهد شد."
                      : "درخواست لغو ثبت شد؛ وضعیت لغوشده فقط پس از تأیید Provider نمایش داده می‌شود.",
                  "success"
                );
              } catch (error) {
                await loadVideoGenerationHistory();
                message("#video-generation-history-message", error.message, "error");
              }
            }
          ));
          card.append(actionButton("تطبیق نتیجهٔ قبلی", async () => {
            if (!window.confirm("فقط وضعیت درخواست قبلی بررسی شود؟ هیچ درخواست تولید جدیدی ارسال نمی‌شود.")) return;
            const buttons = card.querySelectorAll("button");
            buttons.forEach((button) => { button.disabled = true; });
            try {
              const result = await api(
                "/video-intelligence/generations/" + encodeURIComponent(job.generation_id) + "/reconcile",
                { method: "POST" }
              );
              await loadVideoGenerationHistory();
              message(
                "#video-generation-history-message",
                result.execution === "provider_reconciliation_queued"
                  ? "درخواست بررسی نتیجهٔ قبلی در صف قرار گرفت."
                  : "بررسی نتیجهٔ قبلی از قبل فعال است.",
                "success"
              );
            } catch (error) {
              await loadVideoGenerationHistory();
              message("#video-generation-history-message", error.message, "error");
            }
          }));
        }
        return card;
      },
      "هنوز درخواست تولید ویدئویی ثبت نشده است."
    );
    $("#video-generation-history-more").hidden = !videoGenerationHistoryCursor;
  }

  async function loadVideoGenerationHistory(append = false) {
    if (append && !videoGenerationHistoryCursor) return;
    const sequence = ++videoGenerationHistoryRequestSequence;
    const refreshButton = $("#video-generation-history-refresh");
    const moreButton = $("#video-generation-history-more");
    refreshButton.disabled = true;
    if (append) moreButton.disabled = true;
    message(
      "#video-generation-history-message",
      append ? "در حال دریافت صفحهٔ بعدی…" : "در حال دریافت تاریخچهٔ امن…"
    );
    const params = new URLSearchParams({ limit: "20" });
    if (append && videoGenerationHistoryCursor) {
      params.set("before_created_at", videoGenerationHistoryCursor.before_created_at);
      params.set("before_generation_id", videoGenerationHistoryCursor.before_generation_id);
    }
    try {
      const payload = await api("/video-intelligence/generations?" + params.toString());
      if (sequence !== videoGenerationHistoryRequestSequence) return;
      const incoming = Array.isArray(payload.items) ? payload.items : [];
      if (append) {
        const merged = new Map(
          videoGenerationHistoryItems.map((item) => [item.generation_id, item])
        );
        for (const item of incoming) merged.set(item.generation_id, item);
        videoGenerationHistoryItems = Array.from(merged.values());
      } else {
        videoGenerationHistoryItems = incoming;
      }
      videoGenerationHistoryCursor = payload.next_cursor || null;
      renderVideoGenerationHistory();
      message(
        "#video-generation-history-message",
        videoGenerationHistoryItems.length
          ? videoGenerationHistoryItems.length + " درخواست در تاریخچه بارگذاری شده است."
          : "هنوز درخواست تولید ویدئویی ثبت نشده است.",
        "success"
      );
    } catch (error) {
      if (sequence === videoGenerationHistoryRequestSequence) {
        message("#video-generation-history-message", error.message, "error");
      }
    } finally {
      if (sequence === videoGenerationHistoryRequestSequence) {
        refreshButton.disabled = false;
        moreButton.disabled = false;
      }
    }
  }

  const DEVICE_TOOL_PERMISSIONS = [
    "device.registry.read",
    "device.app_launch",
  ];

  function devicePermissionLabel(permission) {
    return permission === "device.registry.read"
      ? "مشاهدهٔ دستگاه‌های Pair شده"
      : permission === "device.app_launch"
        ? "صف‌کردن بازکردن برنامهٔ مجاز"
        : permission;
  }

  function renderDeviceAgentGrant(grant) {
    const expiresAt = new Date(grant.expires_at);
    const grantedAt = new Date(grant.granted_at);
    const expiryLabel = Number.isNaN(expiresAt.getTime())
      ? String(grant.expires_at || "نامشخص")
      : expiresAt.toLocaleString("fa-IR");
    const grantedLabel = Number.isNaN(grantedAt.getTime())
      ? String(grant.granted_at || "نامشخص")
      : grantedAt.toLocaleString("fa-IR");
    const card = recordCard(
      devicePermissionLabel(grant.permission),
      "فعال تا " + expiryLabel,
      "اعطا شده: " + grantedLabel
    );
    card.append(deleteButton("لغو فوری مجوز", async () => {
      if (!window.confirm("این مجوز دستگاه فوراً لغو شود؟")) return;
      try {
        await api("/tools/grants/" + encodeURIComponent(grant.permission), { method: "DELETE" });
        const refreshed = await loadDeviceAgentAccess();
        message(
          "#device-agent-access-message",
          refreshed ? "مجوز دستگاه لغو شد." : "درخواست لغو ارسال شد، اما وضعیت تازه قابل تأیید نیست.",
          refreshed ? "success" : "error"
        );
      } catch (error) {
        message("#device-agent-access-message", error.message, "error");
      }
    }));
    return card;
  }

  function renderDeviceAgentDevice(device) {
    const platformLabel = device.platform === "windows"
      ? "Windows"
      : device.platform === "android" ? "Android" : String(device.platform || "نامشخص");
    const scopes = Array.isArray(device.granted_scopes) ? device.granted_scopes : [];
    const lastSeen = device.last_seen_at
      ? new Date(device.last_seen_at).toLocaleString("fa-IR")
      : "هنوز Heartbeat ثبت نشده";
    const card = recordCard(
      String(device.label || "بدون برچسب") + " · " + platformLabel,
      "وضعیت: " + String(device.status || "unknown") + " · Runtime: " + String(device.runtime_state || "unknown"),
      "Device ID: " + String(device.device_id || "") + " · Scopeها: " + scopes.join(", ") + " · آخرین Heartbeat: " + lastSeen
    );
    return card;
  }

  function appendSelectOption(select, label, value) {
    const option = document.createElement("option");
    option.textContent = label;
    option.value = value;
    select.append(option);
  }

  function updateDeviceAppLaunchOptions() {
    const deviceSelect = $("#device-app-launch-device");
    const appSelect = $("#device-app-launch-alias");
    const submitButton = $("#device-app-launch-submit");
    const selectedDevice = deviceAgentDevices.find(
      (item) => item.device_id === deviceSelect.value
    ) || null;
    const hasRegistryGrant = deviceAgentGrants.some(
      (item) => item.permission === "device.registry.read"
    );
    const hasLaunchGrant = deviceAgentGrants.some(
      (item) => item.permission === "device.app_launch"
    );
    const available = deviceAgentToolsAvailable.registry && deviceAgentToolsAvailable.appLaunch;
    const ownerAuthorized = hasRegistryGrant && hasLaunchGrant && available;
    const deviceReady = Boolean(
      selectedDevice &&
      selectedDevice.status === "active" &&
      Array.isArray(selectedDevice.granted_scopes) &&
      selectedDevice.granted_scopes.includes("app.launch")
    );
    const aliases = selectedDevice && selectedDevice.platform === "windows"
      ? ["notepad", "calculator", "explorer", "browser", "chatgpt"]
      : selectedDevice && selectedDevice.platform === "android"
        ? ["chatgpt", "browser"]
        : [];

    const previous = appSelect.value;
    appSelect.replaceChildren();
    if (!selectedDevice) {
      appendSelectOption(appSelect, "ابتدا دستگاه را انتخاب کنید", "");
    } else if (!deviceReady) {
      appendSelectOption(appSelect, "این دستگاه Scope مربوط به app.launch را ندارد", "");
    } else if (!aliases.length) {
      appendSelectOption(appSelect, "برای این پلتفرم برنامه‌ای در فهرست مجاز نیست", "");
    } else {
      appendSelectOption(appSelect, "انتخاب برنامهٔ مجاز", "");
      for (const alias of aliases) appendSelectOption(appSelect, alias, alias);
      if (aliases.includes(previous)) appSelect.value = previous;
    }
    deviceSelect.disabled = !hasRegistryGrant || !deviceAgentToolsAvailable.registry || !deviceAgentDevices.length;
    appSelect.disabled = !deviceReady || !aliases.length;
    submitButton.disabled = !ownerAuthorized || !deviceReady || !appSelect.value;
  }

  async function loadDeviceRegistry() {
    const refreshButton = $("#device-registry-refresh-button");
    const hasRegistryGrant = deviceAgentGrants.some(
      (item) => item.permission === "device.registry.read"
    );
    if (!deviceAgentToolsAvailable.registry || !hasRegistryGrant) {
      deviceAgentDevices = [];
      renderEmpty($("#device-agent-device-list"), "برای مشاهدهٔ دستگاه‌ها، مجوز موقت مشاهده را فعال کنید.");
      $("#device-app-launch-device").replaceChildren(element("option", "ابتدا مجوز مشاهده را فعال کنید"));
      $("#device-app-launch-alias").replaceChildren(element("option", "ابتدا دستگاه را انتخاب کنید"));
      updateDeviceAppLaunchOptions();
      return false;
    }

    refreshButton.disabled = true;
    message("#device-agent-access-message", "در حال دریافت فهرست دستگاه‌های متعلق به این حساب…");
    try {
      const response = await api("/tools/device.registry.list/invoke", {
        method: "POST",
        body: { payload: {} },
      });
      const result = response && response.result;
      if (!result || !Array.isArray(result.devices)) {
        throw new Error("پاسخ فهرست دستگاه‌ها نامعتبر است؛ هیچ عملیاتی اجرا نشد.");
      }
      deviceAgentDevices = result.devices.slice(0, 100);
      renderRecords(
        "#device-agent-device-list",
        deviceAgentDevices,
        renderDeviceAgentDevice,
        "هیچ دستگاهی برای این حساب Pair نشده است."
      );

      const deviceSelect = $("#device-app-launch-device");
      const previous = deviceSelect.value;
      deviceSelect.replaceChildren();
      appendSelectOption(deviceSelect, "انتخاب دستگاه", "");
      for (const device of deviceAgentDevices.filter((item) => item.status === "active")) {
        const label = String(device.label || device.platform) + " · " + String(device.platform);
        appendSelectOption(deviceSelect, label, String(device.device_id));
      }
      if (deviceAgentDevices.some((item) => item.device_id === previous && item.status === "active")) {
        deviceSelect.value = previous;
      }
      updateDeviceAppLaunchOptions();
      message(
        "#device-agent-access-message",
        deviceAgentDevices.length + " دستگاه در فهرست مالک دریافت شد؛ هیچ اعتبارنامه‌ای نمایش داده نشده است.",
        "success"
      );
      return true;
    } catch (error) {
      deviceAgentDevices = [];
      renderEmpty($("#device-agent-device-list"), "فهرست دستگاه‌ها دریافت نشد.");
      $("#device-app-launch-device").replaceChildren(element("option", "فهرست دستگاه‌ها در دسترس نیست"));
      updateDeviceAppLaunchOptions();
      message("#device-agent-access-message", error.message, "error");
      return false;
    } finally {
      refreshButton.disabled = !deviceAgentGrants.some(
        (item) => item.permission === "device.registry.read"
      );
    }
  }

  async function loadDeviceAgentAccess() {
    const registryGrantButton = $("#device-registry-grant-button");
    const launchGrantButton = $("#device-app-launch-grant-button");
    const refreshButton = $("#device-agent-grants-refresh");
    const readiness = $("#device-agent-readiness");
    refreshButton.disabled = true;
    try {
      const [grantsResult, toolsResult] = await Promise.allSettled([
        api("/tools/grants"),
        api("/tools"),
      ]);
      if (grantsResult.status !== "fulfilled") throw grantsResult.reason;
      const grants = Array.isArray(grantsResult.value) ? grantsResult.value : [];
      const tools = toolsResult.status === "fulfilled" && Array.isArray(toolsResult.value)
        ? toolsResult.value
        : [];
      deviceAgentToolsAvailable = {
        registry: tools.some((item) => item.name === "device.registry.list"),
        appLaunch: tools.some((item) => item.name === "device.app_launch.submit"),
      };
      deviceAgentGrants = grants.filter(
        (item) => DEVICE_TOOL_PERMISSIONS.includes(item.permission)
      );
      renderRecords(
        "#device-agent-grant-list",
        deviceAgentGrants,
        renderDeviceAgentGrant,
        "هیچ مجوز فعال دستگاه برای این حساب ثبت نشده است."
      );

      const hasRegistry = deviceAgentGrants.some((item) => item.permission === "device.registry.read");
      const hasLaunch = deviceAgentGrants.some((item) => item.permission === "device.app_launch");
      const toolsAvailable = deviceAgentToolsAvailable.registry && deviceAgentToolsAvailable.appLaunch;
      if (!toolsAvailable) {
        readiness.textContent = "ابزارهای دستگاه در دسترس نیستند";
        readiness.className = "status-pill status-muted";
      } else if (hasRegistry && hasLaunch) {
        readiness.textContent = "هر دو مجوز مالک فعال‌اند";
        readiness.className = "status-pill";
      } else {
        readiness.textContent = "نیازمند مجوز مالک";
        readiness.className = "status-pill status-warning";
      }
      registryGrantButton.disabled = !toolsAvailable;
      launchGrantButton.disabled = !toolsAvailable;
      refreshButton.disabled = false;
      if (toolsResult.status === "rejected") {
        message("#device-agent-access-message", "کاتالوگ ابزارهای دستگاه دریافت نشد؛ هیچ عملیاتی صف نشد.", "error");
        deviceAgentToolsAvailable = { registry: false, appLaunch: false };
      }
      await loadDeviceRegistry();
      return true;
    } catch (error) {
      deviceAgentToolsAvailable = { registry: false, appLaunch: false };
      deviceAgentGrants = [];
      deviceAgentDevices = [];
      readiness.textContent = "وضعیت مجوز قابل دریافت نیست";
      readiness.className = "status-pill status-muted";
      registryGrantButton.disabled = true;
      launchGrantButton.disabled = true;
      refreshButton.disabled = true;
      renderEmpty($("#device-agent-grant-list"), "فهرست مجوزهای دستگاه دریافت نشد.");
      renderEmpty($("#device-agent-device-list"), "فهرست دستگاه‌ها دریافت نشد.");
      updateDeviceAppLaunchOptions();
      message("#device-agent-access-message", error.message, "error");
      return false;
    }
  }

  async function saveDeviceAgentGrant(permission) {
    if (!DEVICE_TOOL_PERMISSIONS.includes(permission)) return;
    const form = $("#device-agent-grant-form");
    const expiresInSeconds = Number(new FormData(form).get("expires_in_seconds"));
    if (![600, 3600, 86400].includes(expiresInSeconds)) {
      message("#device-agent-access-message", "مدت مجوز انتخاب‌شده معتبر نیست.", "error");
      return;
    }
    const button = permission === "device.registry.read"
      ? $("#device-registry-grant-button")
      : $("#device-app-launch-grant-button");
    if (!window.confirm(
      permission === "device.registry.read"
        ? "اجازهٔ مشاهدهٔ فرادادهٔ دستگاه‌های Pair شده برای مدت انتخاب‌شده اعطا شود؟"
        : "اجازهٔ صف‌کردن بازکردن برنامه‌های مجاز روی دستگاه‌های دارای Scope app.launch برای مدت انتخاب‌شده اعطا شود؟"
    )) return;
    button.disabled = true;
    try {
      await api("/tools/grants/" + encodeURIComponent(permission), {
        method: "PUT",
        body: { expires_in_seconds: expiresInSeconds },
      });
      await loadDeviceAgentAccess();
      message(
        "#device-agent-access-message",
        "مجوز مالک ثبت یا تمدید شد. اجرای دستگاه همچنان به Scope مستقل همان دستگاه نیاز دارد.",
        "success"
      );
    } catch (error) {
      message("#device-agent-access-message", error.message, "error");
    } finally {
      updateDeviceAppLaunchOptions();
    }
  }

  async function submitDeviceAppLaunch(event) {
    event.preventDefault();
    const deviceId = $("#device-app-launch-device").value;
    const app = $("#device-app-launch-alias").value;
    const device = deviceAgentDevices.find((item) => item.device_id === deviceId);
    if (!device || device.status !== "active" || !app
      || !deviceAgentToolsAvailable.registry || !deviceAgentToolsAvailable.appLaunch
      || !deviceAgentGrants.some((item) => item.permission === "device.registry.read")
      || !deviceAgentGrants.some((item) => item.permission === "device.app_launch")
      || !Array.isArray(device.granted_scopes) || !device.granted_scopes.includes("app.launch")) {
      message("#device-app-launch-message", "دستگاه یا مجوز لازم معتبر نیست؛ درخواست ارسال نشد.", "error");
      return;
    }
    const fingerprint = deviceId + ":" + app;
    if (!pendingDeviceLaunchKey || pendingDeviceLaunchFingerprint !== fingerprint) {
      pendingDeviceLaunchKey = crypto.randomUUID();
      pendingDeviceLaunchFingerprint = fingerprint;
    }
    if (!window.confirm(
      "فقط درخواست بازکردن «" + app + "» روی دستگاه «" +
      String(device.label || device.platform) + "» به Hub صف شود؟ اجرای واقعی بعداً توسط دستگاه گزارش خواهد شد."
    )) return;

    const button = $("#device-app-launch-submit");
    const output = $("#device-app-launch-result");
    button.disabled = true;
    message("#device-app-launch-message", "در حال ثبت درخواست در صف Hub…");
    try {
      const response = await api("/tools/device.app_launch.submit/invoke", {
        method: "POST",
        body: {
          payload: {
            device_id: deviceId,
            app,
            idempotency_key: pendingDeviceLaunchKey,
          },
        },
      });
      const result = response && response.result;
      const task = result && result.task;
      if (!task || !task.task_id || typeof task.status !== "string") {
        throw new Error("Hub شناسه یا وضعیت معتبر برای وظیفه برنگرداند؛ وضعیت را بررسی کنید.");
      }
      output.textContent = [
        result.idempotent_replay
          ? "این شناسهٔ idempotency قبلاً ثبت شده است؛ وضعیت فعلی وظیفه نمایش داده می‌شود."
          : "درخواست در صف Hub ثبت شد؛ اجرای برنامه هنوز تأیید نشده است.",
        "Task ID: " + String(task.task_id),
        "Device ID: " + String(task.device_id),
        "App: " + String(task.app),
        "Status: " + String(task.status),
        "Idempotent replay: " + String(Boolean(result.idempotent_replay)),
      ].join("\n");
      pendingDeviceLaunchKey = null;
      pendingDeviceLaunchFingerprint = null;
      message(
        "#device-app-launch-message",
        result.idempotent_replay
          ? "وضعیت قبلی وظیفه بازیابی شد؛ نتیجهٔ دستگاه مستقل از پاسخ صف بررسی می‌شود."
          : "درخواست صف شد. نتیجهٔ اجرا باید از گزارش دستگاه تأیید شود.",
        "success"
      );
    } catch (error) {
      message("#device-app-launch-message", error.message, "error");
      output.textContent = "نتیجهٔ درخواست نامشخص است. برای جلوگیری از ثبت تکراری، Retry همین انتخاب از کلید idempotency موجود استفاده می‌کند.\n" + error.message;
    } finally {
      updateDeviceAppLaunchOptions();
    }
  }

  function renderCloudflareGrant(grant) {
    const expiresAt = new Date(grant.expires_at);
    const grantedAt = new Date(grant.granted_at);
    const expiryLabel = Number.isNaN(expiresAt.getTime())
      ? String(grant.expires_at || "نامشخص")
      : expiresAt.toLocaleString("fa-IR");
    const grantedLabel = Number.isNaN(grantedAt.getTime())
      ? String(grant.granted_at || "نامشخص")
      : grantedAt.toLocaleString("fa-IR");
    const card = recordCard(
      "cloudflare.read",
      "فعال تا " + expiryLabel,
      "اعطا شده: " + grantedLabel + " · شناسه: " + String(grant.grant_id || "نامشخص")
    );
    card.append(deleteButton("لغو فوری مجوز", async () => {
      if (!window.confirm("مجوز موقت خواندن Cloudflare فوراً لغو شود؟")) return;
      try {
        await api("/tools/grants/cloudflare.read", { method: "DELETE" });
        const refreshed = await loadCloudflareReadAccess();
        message(
          "#cloudflare-access-message",
          refreshed ? "مجوز خواندن لغو شد." : "درخواست لغو ثبت شد؛ اما فهرست مجوزها تازه‌سازی نشد.",
          refreshed ? "success" : "error"
        );
      } catch (error) {
        message("#cloudflare-access-message", error.message, "error");
      }
    }));
    return card;
  }

  async function loadCloudflareReadAccess() {
    const grantButton = $("#cloudflare-grant-submit");
    const inventoryButton = $("#cloudflare-inventory-button");
    const settingsButton = $("#cloudflare-worker-settings-button");
    const readiness = $("#cloudflare-readiness");
    try {
      const [grantsResult, toolsResult] = await Promise.allSettled([
        api("/tools/grants"),
        api("/tools"),
      ]);
      if (grantsResult.status !== "fulfilled") throw grantsResult.reason;
      const grants = Array.isArray(grantsResult.value) ? grantsResult.value : [];
      const tools = toolsResult.status === "fulfilled" && Array.isArray(toolsResult.value)
        ? toolsResult.value
        : [];
      const activeGrant = grants.find((item) => item.permission === "cloudflare.read") || null;
      cloudflareInventoryAvailable = tools.some(
        (item) => item.name === "cloudflare.inventory.snapshot"
      );
      cloudflareWorkerSettingsAvailable = tools.some(
        (item) => item.name === "cloudflare.worker.settings.read"
      );
      activeCloudflareReadGrant = Boolean(activeGrant);
      renderRecords(
        "#cloudflare-grant-list",
        activeGrant ? [activeGrant] : [],
        renderCloudflareGrant,
        "هیچ مجوز فعال Cloudflare برای این حساب ثبت نشده است."
      );

      if (!cloudflareInventoryAvailable && !cloudflareWorkerSettingsAvailable) {
        readiness.textContent = toolsResult.status === "rejected"
          ? "وضعیت Gateway قابل تأیید نیست"
          : "Gateway در این محیط پیکربندی نشده است";
        readiness.className = "status-pill status-muted";
      } else {
        readiness.textContent = activeGrant
          ? "Gateway پیکربندی شده · مجوز موقت فعال"
          : "Gateway پیکربندی شده · نیازمند مجوز موقت";
        readiness.className = activeGrant
          ? "status-pill"
          : "status-pill status-warning";
      }
      grantButton.disabled = !(cloudflareInventoryAvailable || cloudflareWorkerSettingsAvailable);
      inventoryButton.disabled = !(cloudflareInventoryAvailable && activeCloudflareReadGrant);
      settingsButton.disabled = !(cloudflareWorkerSettingsAvailable && activeCloudflareReadGrant);
      if (toolsResult.status === "rejected") {
        message("#cloudflare-access-message", "فهرست ابزارهای Gateway دریافت نشد؛ هیچ درخواست Cloudflare اجرا نشده است.", "error");
      } else {
        message("#cloudflare-access-message", "");
      }
      return true;
    } catch (error) {
      cloudflareInventoryAvailable = false;
      cloudflareWorkerSettingsAvailable = false;
      activeCloudflareReadGrant = false;
      readiness.textContent = "وضعیت مجوز قابل دریافت نیست";
      readiness.className = "status-pill status-muted";
      grantButton.disabled = true;
      inventoryButton.disabled = true;
      settingsButton.disabled = true;
      renderEmpty($("#cloudflare-grant-list"), "فهرست مجوزهای حساب دریافت نشد.");
      message("#cloudflare-access-message", error.message, "error");
      return false;
    }
  }

  async function saveCloudflareReadGrant(event) {
    event.preventDefault();
    if (!(cloudflareInventoryAvailable || cloudflareWorkerSettingsAvailable)) return;
    const form = event.currentTarget;
    const button = $("#cloudflare-grant-submit");
    const expiresInSeconds = Number(new FormData(form).get("expires_in_seconds"));
    if (![600, 3600, 86400].includes(expiresInSeconds)) {
      message("#cloudflare-access-message", "مدت مجوز انتخاب‌شده معتبر نیست.", "error");
      return;
    }
    if (!window.confirm("مجوز فقط‌خواندنی Cloudflare برای مدت انتخاب‌شده اعطا یا تمدید شود؟")) return;
    button.disabled = true;
    try {
      await api("/tools/grants/cloudflare.read", {
        method: "PUT",
        body: { expires_in_seconds: expiresInSeconds },
      });
      const refreshed = await loadCloudflareReadAccess();
      message(
        "#cloudflare-access-message",
        refreshed
          ? "مجوز فقط‌خواندنی اعطا یا تمدید شد؛ انقضای آن در فهرست بالا نمایش داده می‌شود."
          : "درخواست مجوز ثبت شد؛ اما وضعیت تازهٔ آن قابل دریافت نیست.",
        refreshed ? "success" : "error"
      );
    } catch (error) {
      message("#cloudflare-access-message", error.message, "error");
    } finally {
      button.disabled = !(cloudflareInventoryAvailable || cloudflareWorkerSettingsAvailable);
    }
  }

  async function inspectCloudflareInventory() {
    if (!cloudflareInventoryAvailable || !activeCloudflareReadGrant) return;
    const button = $("#cloudflare-inventory-button");
    const output = $("#cloudflare-inventory-result");
    button.disabled = true;
    output.textContent = "در حال دریافت فرادادهٔ فقط‌خواندنی از Gateway…";
    try {
      const response = await api("/tools/cloudflare.inventory.snapshot/invoke", {
        method: "POST",
        body: { payload: {} },
      });
      const snapshot = response && response.result;
      if (
        !snapshot
        || snapshot.read_only !== true
        || snapshot.deployment_performed !== false
        || !Array.isArray(snapshot.workers)
        || !Array.isArray(snapshot.routes)
        || !Array.isArray(snapshot.databases)
      ) {
        throw new Error("پاسخ Gateway با قرارداد Snapshot فقط‌خواندنی سازگار نیست.");
      }
      const limit = 50;
      const visible = {
        observed_at: snapshot.observed_at,
        worker_count: snapshot.worker_count,
        route_count: snapshot.route_count,
        database_count: snapshot.database_count,
        workers: snapshot.workers.slice(0, limit),
        routes: snapshot.routes.slice(0, limit),
        databases: snapshot.databases.slice(0, limit),
      };
      output.textContent = JSON.stringify(visible, null, 2);
      if (
        snapshot.workers.length > limit
        || snapshot.routes.length > limit
        || snapshot.databases.length > limit
      ) {
        output.textContent += "\nنمایش هر فهرست به ۵۰ مورد محدود شده است.";
      }
      message("#cloudflare-access-message", "Snapshot فقط‌خواندنی دریافت شد؛ هیچ منبعی تغییر نکرد.", "success");
    } catch (error) {
      output.textContent = error.message;
      await loadCloudflareReadAccess();
      message("#cloudflare-access-message", error.message, "error");
    } finally {
      button.disabled = !(cloudflareInventoryAvailable && activeCloudflareReadGrant);
    }
  }

  async function inspectCloudflareWorkerSettings(event) {
    event.preventDefault();
    if (!cloudflareWorkerSettingsAvailable || !activeCloudflareReadGrant) return;
    const form = event.currentTarget;
    if (!form.reportValidity()) return;
    const scriptName = String(new FormData(form).get("script_name") || "").trim();
    const button = $("#cloudflare-worker-settings-button");
    const output = $("#cloudflare-worker-settings-result");
    button.disabled = true;
    output.textContent = "در حال خواندن فرادادهٔ تنظیمات Worker…";
    try {
      const response = await api("/tools/cloudflare.worker.settings.read/invoke", {
        method: "POST",
        body: { payload: { script_name: scriptName } },
      });
      const settings = response && response.result && response.result.settings;
      if (!settings || !Array.isArray(settings.bindings)) {
        throw new Error("پاسخ Gateway با قرارداد فرادادهٔ تنظیمات سازگار نیست.");
      }
      output.textContent = JSON.stringify({
        script_name: scriptName,
        compatibility_date: settings.compatibility_date,
        usage_model: settings.usage_model,
        bindings: settings.bindings,
      }, null, 2);
      message("#cloudflare-access-message", "فرادادهٔ تنظیمات Worker دریافت شد؛ هیچ مقدار Binding یا Secret خوانده نشد.", "success");
    } catch (error) {
      output.textContent = error.message;
      await loadCloudflareReadAccess();
      message("#cloudflare-access-message", error.message, "error");
    } finally {
      button.disabled = !(cloudflareWorkerSettingsAvailable && activeCloudflareReadGrant);
    }
  }

  async function refreshAll() {
    try {
      await Promise.all([
        loadOverview(),
        loadContentDrafts(),
        loadResourceReplyConfig(),
        loadMediaAssets(),
        loadVideoGenerationProviders(),
        loadVideoGenerationHistory(),
        loadVideoSceneJobs(),
        loadMemory(),
        loadKnowledge(),
        loadTelegramClients(),
        loadAgentProposalTools(),
        loadAgentProposals(),
        loadResearch(),
        loadCloudflareReadAccess(),
        loadDeviceAgentAccess(),
      ]);
      if (activeVideoSceneJobId) {
        await refreshActiveVideoSceneJob();
      }
      if (activeVideoAnalysisId) {
        $("#video-analysis-refresh").disabled = false;
        await refreshVideoAnalysis();
      } else {
        canSubmitVideoRender = false;
        clearVideoRenderState();
      }
    } catch (error) {
      message("#workspace-message", error.message, "error");
    }
  }

  async function submitVideoGeneration(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const submitButton = $("#video-generation-submit-button");
    const values = new FormData(form);
    const selected = String(values.get("provider") || "");
    const provider = videoGenerationProviders.find(
      (item) => item.provider + "::" + item.model === selected
    );
    const sourceAssetId = $("#video-prompt-source").value;
    const promptResult = videoPromptResults.find((item) => item.asset_id === sourceAssetId);
    const prompt = promptResult && promptResult.prompt;
    if (!provider || !prompt || !activeVideoAnalysisId || videoPromptAnalysisId !== activeVideoAnalysisId) {
      message("#video-generation-submit-message", "ابتدا Provider معتبر را انتخاب و Prompt را از تحلیل معنایی فعال تولید کنید.", "error");
      return;
    }
    const durationSeconds = Number(values.get("duration_seconds"));
    const maxRemoteCost = Number(values.get("max_remote_cost_usd"));
    if (!Number.isInteger(durationSeconds) || durationSeconds < 3 || durationSeconds > 60
      || !Number.isFinite(maxRemoteCost) || maxRemoteCost < 0 || maxRemoteCost > 10000) {
      message("#video-generation-submit-message", "مدت یا سقف هزینه معتبر نیست.", "error");
      return;
    }
    const remoteProcessingApproved = values.get("remote_processing_approved") === "on";
    const remoteSpendApproved = values.get("remote_spend_approved") === "on";
    if (provider.local !== true && !(remoteProcessingApproved && remoteSpendApproved)) {
      message("#video-generation-submit-message", "برای Provider راه‌دور، هر دو رضایت پردازش و هزینه الزامی است.", "error");
      return;
    }
    const request = {
      analysis_id: activeVideoAnalysisId,
      provider: provider.provider,
      model: provider.model,
      prompt,
      aspect_ratio: promptResult.aspect_ratio || $("#video-prompt-aspect-ratio").value,
      duration_seconds: durationSeconds,
      resolution: String(values.get("resolution") || "720p"),
      remote_processing_approved: remoteProcessingApproved,
      remote_spend_approved: remoteSpendApproved,
      max_remote_cost_usd: maxRemoteCost,
    };
    let fingerprint;
    try {
      if (!crypto.subtle || typeof crypto.subtle.digest !== "function") {
        throw new Error("محیط امن مرورگر برای ساخت کلید idempotency در دسترس نیست.");
      }
      const fingerprintBytes = await crypto.subtle.digest(
        "SHA-256",
        new TextEncoder().encode(JSON.stringify(request))
      );
      fingerprint = Array.from(new Uint8Array(fingerprintBytes))
        .map((value) => value.toString(16).padStart(2, "0"))
        .join("");
    } catch {
      message("#video-generation-submit-message", "امکان ساخت شناسهٔ امن درخواست وجود ندارد؛ ارسال انجام نشد.", "error");
      return;
    }
    if (!pendingVideoGenerationKey || pendingVideoGenerationFingerprint !== fingerprint) {
      pendingVideoGenerationKey = crypto.randomUUID();
      pendingVideoGenerationFingerprint = fingerprint;
      sessionStorage.setItem("mrh_video_generation_pending_key", pendingVideoGenerationKey);
      sessionStorage.setItem("mrh_video_generation_pending_fingerprint", fingerprint);
    }
    submitButton.disabled = true;
    message("#video-generation-submit-message", "در حال ثبت درخواست؛ هنوز هیچ Providerی اجرا نمی‌شود…");
    try {
      const response = await api(
        "/video-intelligence/analyses/" + encodeURIComponent(activeVideoAnalysisId) + "/generations",
        {
          method: "POST",
          headers: { "Idempotency-Key": pendingVideoGenerationKey },
          body: {
            provider: request.provider,
            model: request.model,
            prompt: request.prompt,
            aspect_ratio: request.aspect_ratio,
            duration_seconds: request.duration_seconds,
            resolution: request.resolution,
            remote_processing_approved: request.remote_processing_approved,
            remote_spend_approved: request.remote_spend_approved,
            max_remote_cost_usd: request.max_remote_cost_usd,
          },
        }
      );
      pendingVideoGenerationKey = null;
      pendingVideoGenerationFingerprint = null;
      sessionStorage.removeItem("mrh_video_generation_pending_key");
      sessionStorage.removeItem("mrh_video_generation_pending_fingerprint");
      await loadVideoGenerationHistory();
      message(
        "#video-generation-submit-message",
        "درخواست ثبت شد. Job " + response.generation_id + " اکنون منتظر تأیید مستقل مالک است؛ هیچ Providerی پیش از تأیید اجرا نمی‌شود.",
        "success"
      );
    } catch (error) {
      // Retain the same idempotency key so a retry cannot create a duplicate job.
      message("#video-generation-submit-message", error.message + "؛ در تلاش مجدد همان کلید idempotency استفاده می‌شود.", "error");
    } finally {
      submitButton.disabled = videoGenerationProviders.length === 0;
    }
  }


  $("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const password = String(form.get("password") || "");
    try {
      const session = await api("/auth/login", {
        method: "POST",
        auth: false,
        body: { username: String(form.get("username") || "owner"), password },
      });
      token = session.access_token;
      sessionStorage.setItem(tokenKey, token);
      event.currentTarget.reset();
      $("#login-form").elements.username.value = "owner";
      setAuthenticated(true);
      await refreshAll();
      message("#auth-message", "");
    } catch (error) {
      message("#auth-message", error.message, "error");
    }
  });

  $("#setup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const password = String(new FormData(event.currentTarget).get("password") || "");
    try {
      await api("/auth/setup", { method: "POST", auth: false, body: { password } });
      const session = await api("/auth/login", {
        method: "POST",
        auth: false,
        body: { username: "owner", password },
      });
      token = session.access_token;
      sessionStorage.setItem(tokenKey, token);
      event.currentTarget.reset();
      setAuthenticated(true);
      await refreshAll();
      message("#auth-message", "حساب مالک ساخته شد و وارد شدید.", "success");
    } catch (error) {
      message("#auth-message", error.message, "error");
    }
  });

  $("#telegram-pairing-form").addEventListener("submit", createTelegramPairing);
  $("#telegram-clients-refresh").addEventListener("click", loadTelegramClients);
  $("#telegram-pairing-copy").addEventListener("click", async () => {
    const code = $("#telegram-pairing-code").value;
    if (!code) return;
    try {
      await navigator.clipboard.writeText(code);
      message("#telegram-pairing-message", "کد اتصال کپی شد؛ آن را فقط در گفت‌وگوی خصوصی ربات استفاده کنید.", "success");
    } catch {
      $("#telegram-pairing-code").focus();
      $("#telegram-pairing-code").select();
      message("#telegram-pairing-message", "کپی خودکار در دسترس نیست؛ کد انتخاب شد تا آن را دستی کپی کنید.");
    }
  });
  $("#telegram-pairing-clear").addEventListener("click", () => {
    $("#telegram-pairing-code").value = "";
    $("#telegram-pairing-code-panel").hidden = true;
    message("#telegram-pairing-message", "کد از صفحه پاک شد.");
  });

  $("#workflow-refresh-button").addEventListener("click", () =>
    loadOverview().catch((error) => message("#workspace-message", error.message, "error"))
  );
  $("#workflow-resume-check").addEventListener("click", checkWorkflowResume);
  $("#workflow-resume-form").addEventListener("submit", queueWorkflowResume);
  $("#workflow-reconciliation-form").addEventListener("submit", reconcileWorkflowOutcome);

  $("#logout-button").addEventListener("click", async () => {
    try { await api("/auth/logout", { method: "POST" }); } catch { /* Clear the browser token even if the API is unavailable. */ }
    endSession();
  });
  $("#refresh-button").addEventListener("click", refreshAll);

  $("#video-generation-providers-refresh").addEventListener("click", loadVideoGenerationProviders);
  $("#video-generation-submit-form").addEventListener("submit", submitVideoGeneration);
  $("#video-generation-route-preview-form").addEventListener("submit", previewVideoGenerationRoute);
  $("#video-generation-history-refresh").addEventListener("click", () => loadVideoGenerationHistory());
  $("#video-generation-history-more").addEventListener("click", () => loadVideoGenerationHistory(true));
  $("#video-scene-job-form").addEventListener("submit", submitVideoSceneJob);
  $("#video-scene-history-refresh").addEventListener("click", () => loadVideoSceneJobs());
  $("#video-scene-history-more").addEventListener("click", () => loadVideoSceneJobs(true));
  $("#video-scene-job-refresh").addEventListener("click", refreshActiveVideoSceneJob);
  $("#video-analysis-form").addEventListener("submit", submitVideoAnalysis);
  $("#video-analysis-refresh").addEventListener("click", refreshVideoAnalysis);
  $("#video-render-preflight").addEventListener("click", preflightVideoRender);
  $("#video-render-submit").addEventListener("click", submitVideoRender);
  $("#video-render-refresh").addEventListener("click", refreshVideoRender);
  $("#video-render-cancel").addEventListener("click", cancelVideoRender);
  $("#video-compose-prompt").addEventListener("click", () => composeVideoPrompt());
  $("#video-prompt-source").addEventListener("change", handleVideoPromptSourceChange);
  $("#video-copy-prompt").addEventListener("click", copyVideoPrompt);
  $("#video-storyboard-draft-select").addEventListener("change", selectVideoStoryboardDraft);
  $("#video-storyboard-new").addEventListener("click", startNewVideoStoryboard);
  $("#video-storyboard-add-beat").addEventListener("click", addVideoStoryboardBeat);
  $("#video-storyboard-save").addEventListener("click", saveVideoStoryboardDraft);
  $("#video-storyboard-compose").addEventListener("click", composeVideoPromptFromStoryboard);
  $("#video-storyboard-prepare-render-timeline").addEventListener("click", prepareVideoRenderTimeline);

  $("#media-upload-button").addEventListener("click", uploadSelectedMedia);
  $("#media-refresh-button").addEventListener("click", () =>
    loadMediaAssets().catch((error) => message("#media-message", error.message, "error"))
  );
  $("#content-draft-form").elements.platform.addEventListener("change", updateMediaSelectAvailability);
  $("#resource-reply-config-form").addEventListener("submit", saveResourceReplyConfig);
  $("#resource-reply-preview-button").addEventListener("click", previewResourceReplyConfig);
  $("#resource-reply-reload-button").addEventListener("click", () => {
    loadResourceReplyConfig()
      .then(() => message("#resource-reply-message", "تنظیمات ذخیره‌شده بارگذاری شد.", "success"))
      .catch((error) => message("#resource-reply-message", error.message, "error"));
  });

  $("#content-draft-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const hashtags = String(form.get("hashtags") || "")
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean);
    try {
      await api("/content/drafts", {
        method: "POST",
        body: {
          title: form.get("title"),
          platform: form.get("platform"),
          content_type: form.get("content_type"),
          body: form.get("body"),
          hashtags,
          media_asset_id: String(form.get("media_asset_id") || "").trim() || null,
        },
      });
      event.currentTarget.reset();
      await loadContentDrafts();
      message("#workspace-message", "پیش‌نویس ذخیره شد؛ انتشار خودکار انجام نشده است.", "success");
    } catch (error) { message("#workspace-message", error.message, "error"); }
  });

  $("#memory-form").elements.memory_stage.addEventListener("change", updateMemoryRetentionLimit);
  updateMemoryRetentionLimit();

  $("#memory-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const stage = String(form.get("memory_stage") || "retained");
    const body = {
      category: String(form.get("category") || ""),
      content: String(form.get("content") || ""),
      memory_stage: stage,
    };
    if (stage !== "retained") {
      const days = Number($("#memory-form").elements.retention_days.value);
      const limit = stage === "working" ? 7 : 30;
      if (!Number.isInteger(days) || days < 1 || days > limit) {
        message("#workspace-message", "مدت نگه‌داری از سقف مجاز این مرحله بیشتر است.", "error");
        return;
      }
      body.expires_at = new Date(Date.now() + days * 24 * 60 * 60 * 1000).toISOString();
    }
    try {
      await api("/memory", { method: "POST", body });
      formElement.reset();
      updateMemoryRetentionLimit();
      await loadMemory();
      message("#workspace-message", "یادداشت در مرحلهٔ انتخاب‌شده ذخیره شد.", "success");
    } catch (error) { message("#workspace-message", error.message, "error"); }
  });

  $("#memory-search-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const query = String(values.get("query") || "");
    const selectedStage = String(values.get("memory_stage") || "");
    try {
      const result = await api("/memory/search", {
        method: "POST",
        body: { query, limit: 10, memory_stages: selectedStage ? [selectedStage] : null },
      });
      renderRecords("#memory-results", result.results, (item) =>
        recordCard(
          item.category,
          item.content,
          `${MEMORY_STAGE_LABELS[item.memory_stage] || "نامشخص"} · ${item.verification_status} · ${item.provenance} · ${item.memory_id}`
        ),
      "نتیجه‌ای پیدا نشد.");
    } catch (error) { message("#workspace-message", error.message, "error"); }
  });
  $("#memory-list-button").addEventListener("click", () => loadMemory().catch((error) => message("#workspace-message", error.message, "error")));

  $("#research-discovery-form").addEventListener("submit", submitResearchDiscovery);
  $("#research-discovery-form").elements.source.addEventListener("change", updateResearchDiscoverySource);
  updateResearchDiscoverySource();
  $("#research-opportunity-form").addEventListener("submit", submitResearchOpportunity);
  $("#research-feedback-form").addEventListener("submit", submitResearchFeedback);
  $("#research-outcome-form").addEventListener("submit", submitResearchOutcome);
  $("#research-outcome-form").elements.opportunity_id.addEventListener("change", (event) => {
    loadResearchOutcomes(event.currentTarget.value);
  });
  $("#research-refresh").addEventListener("click", () => {
    loadResearch().catch((error) => message("#research-message", error.message, "error"));
  });

  $("#knowledge-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const document = await api("/knowledge/documents", {
        method: "POST",
        body: {
          title: form.get("title"),
          content: form.get("content"),
          source_ref: String(form.get("source_ref") || "").trim() || null,
          language: "fa",
          trust_classification: "user_supplied",
        },
      });
      event.currentTarget.reset();
      await loadKnowledge();
      message("#workspace-message", `سند ثبت شد؛ ${document.chunk_count} قطعه ساخته شد.`, "success");
    } catch (error) { message("#workspace-message", error.message, "error"); }
  });

  $("#knowledge-search-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = String(new FormData(event.currentTarget).get("query") || "");
    try {
      const result = await api("/knowledge/search", { method: "POST", body: { query, limit: 10 } });
      renderRecords("#knowledge-results", result.results, (item) => {
        const card = recordCard(item.title, item.content, `${item.citation_ref} · ${item.source_ref} · ${item.trust_classification}`);
        return card;
      }, "نتیجه‌ای پیدا نشد.");
    } catch (error) { message("#workspace-message", error.message, "error"); }
  });
  $("#knowledge-list-button").addEventListener("click", () => loadKnowledge().catch((error) => message("#workspace-message", error.message, "error")));

  $("#device-registry-grant-button").addEventListener("click", () => saveDeviceAgentGrant("device.registry.read"));
  $("#device-app-launch-grant-button").addEventListener("click", () => saveDeviceAgentGrant("device.app_launch"));
  $("#device-agent-grants-refresh").addEventListener("click", () => loadDeviceAgentAccess());
  $("#device-registry-refresh-button").addEventListener("click", () => loadDeviceRegistry());
  $("#device-app-launch-device").addEventListener("change", updateDeviceAppLaunchOptions);
  $("#device-app-launch-alias").addEventListener("change", updateDeviceAppLaunchOptions);
  $("#device-app-launch-form").addEventListener("submit", submitDeviceAppLaunch);

    $("#cloudflare-grant-form").addEventListener("submit", saveCloudflareReadGrant);
  $("#cloudflare-grants-refresh").addEventListener("click", () => {
    loadCloudflareReadAccess();
  });
  $("#cloudflare-inventory-button").addEventListener("click", inspectCloudflareInventory);
  $("#cloudflare-worker-settings-form").addEventListener("submit", inspectCloudflareWorkerSettings);
  $("#agent-run-form").addEventListener("submit", runAgent);
  $("#agent-queue-button").addEventListener("click", queueAgentRun);
  $("#agent-queued-refresh-button").addEventListener("click", refreshQueuedAgentRun);
  $("#agent-queued-cancel-button").addEventListener("click", cancelQueuedAgentRun);
  $("#agent-history-refresh-button").addEventListener("click", loadAgentRunHistory);
  $("#agent-proposal-form").addEventListener("submit", createAgentProposal);
  $("#agent-proposals-refresh").addEventListener("click", refreshAgentProposals);
  $("#agent-proposal-tool-options").addEventListener("change", (event) => {
    const selected = $("#agent-proposal-tool-options").querySelectorAll('input[name="allowed_tools"]:checked').length;
    if (selected > 10) {
      event.target.checked = false;
      message("#agent-proposal-message", "حداکثر ۱۰ ابزار را می‌توان در یک پیشنهاد انتخاب کرد.", "error");
    }
  });
  $("#agent-queued-workflow-id").addEventListener("input", (event) => {
    $("#agent-queued-refresh-button").disabled = !event.currentTarget.value.trim();
  });

  function readAgentRunPayload(form) {
    const values = new FormData(form);
    return {
      goal: String(values.get("goal") || ""),
      context_query: String(values.get("context_query") || "").trim() || null,
      provider_mode: String(values.get("provider_mode") || "local"),
      include_memory: form.elements.include_memory.checked,
      include_knowledge: form.elements.include_knowledge.checked,
      knowledge_freshness_policy: String(values.get("knowledge_freshness_policy") || "include_all"),
      max_turns: Number(values.get("max_turns") || 3),
      max_output_tokens: Number(values.get("max_output_tokens") || 512),
    };
  }

  async function queueAgentRun() {
    const form = $("#agent-run-form");
    if (!form.reportValidity()) return;
    const button = $("#agent-queue-button");
    const output = $("#agent-queued-result");
    button.disabled = true;
    output.textContent = "در حال ثبت درخواست در صف…";
    try {
      const requestBody = readAgentRunPayload(form);
      const payloadFingerprint = JSON.stringify(requestBody);
      if (
        !pendingModelRunIdempotencyKey
        || pendingModelRunPayloadFingerprint !== payloadFingerprint
      ) {
        pendingModelRunIdempotencyKey = crypto.randomUUID();
        pendingModelRunPayloadFingerprint = payloadFingerprint;
      }
      const result = await api("/agent/model-runs", {
        method: "POST",
        headers: { "Idempotency-Key": pendingModelRunIdempotencyKey },
        body: requestBody,
      });
      pendingModelRunIdempotencyKey = null;
      pendingModelRunPayloadFingerprint = null;
      activeModelRunWorkflowId = result.workflow_id;
      $("#agent-queued-workflow-id").value = result.workflow_id;
      $("#agent-queued-refresh-button").disabled = false;
      output.textContent = [
        "وضعیت: " + (result.status || "queued"),
        "Workflow: " + result.workflow_id,
        "Task: " + result.task_id,
        "شناسهٔ درخواست تکرارناپذیر ثبت شد.",
        "برای مشاهدهٔ نتیجه، وضعیت را دستی به‌روزرسانی کنید.",
      ].join("\n");
      await refreshQueuedAgentRun();
    } catch (error) {
      output.textContent = error.message;
      message("#workspace-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function refreshQueuedAgentRun() {
    const workflowId = activeModelRunWorkflowId || $("#agent-queued-workflow-id").value.trim();
    if (!workflowId) return;
    activeModelRunWorkflowId = workflowId;
    const output = $("#agent-queued-result");
    try {
      const result = await api(
        "/agent/model-run-workflows/" + encodeURIComponent(workflowId)
      );
      const execution = result.result && result.result.execution
        ? result.result.execution
        : {};
      const step = (result.steps || [])[0] || {};
      output.textContent = [
        "وضعیت Workflow: " + result.status,
        "وضعیت مرحله: " + (step.status || "—"),
        "کد وضعیت: " + (result.last_error_code || "—"),
        "شناسه: " + result.workflow_id,
        execution.status ? "وضعیت اجرای مدل: " + execution.status : "",
        execution.selected_provider
          ? "ارائه‌دهنده: " + (execution.selected_provider.provider || "—")
          : "",
        execution.turns !== undefined ? "نوبت‌ها: " + execution.turns : "",
        execution.tool_calls !== undefined ? "فراخوانی ابزارها: " + execution.tool_calls : "",
        "",
        execution.answer || execution.error || (
          result.status === "recovery_required"
            ? "نتیجهٔ اجرا نامشخص است؛ سیستم آن را خودکار تکرار نمی‌کند."
            : "هنوز نتیجه‌ای ثبت نشده است."
        ),
      ].filter((line) => line !== "").join("\n");
      $("#agent-queued-cancel-button").hidden = !["queued", "running"].includes(result.status);
      message(
        "#workspace-message",
        "وضعیت اجرای صف‌شده به‌روزرسانی شد.",
        ["succeeded", "cancelled"].includes(result.status) ? "success" : ""
      );
    } catch (error) {
      output.textContent = error.message;
      message("#workspace-message", error.message, "error");
    }
  }

  async function cancelQueuedAgentRun() {
    const workflowId = activeModelRunWorkflowId || $("#agent-queued-workflow-id").value.trim();
    if (!workflowId) return;
    activeModelRunWorkflowId = workflowId;
    if (!window.confirm("درخواست لغو اجرای صف‌شده ثبت شود؟")) return;
    try {
      const result = await api(
        "/agent/model-run-workflows/" + encodeURIComponent(workflowId) + "/cancel",
        { method: "POST" }
      );
      $("#agent-queued-result").textContent = "نتیجهٔ درخواست لغو: " + result.status;
      await refreshQueuedAgentRun();
    } catch (error) {
      message("#workspace-message", error.message, "error");
    }
  }


  async function loadAgentRunHistory() {
    const output = $("#agent-history-result");
    const container = $("#agent-run-history");
    output.textContent = "در حال دریافت تاریخچهٔ اجراها…";
    container.replaceChildren();
    try {
      const result = await api("/agent/model-runs?limit=20");
      const runs = Array.isArray(result.runs) ? result.runs : [];
      for (const run of runs) {
        const metadata = run.metadata || {};
        const details = [
          "Provider: " + (metadata.selected_provider || "—"),
          "حالت: " + (metadata.provider_mode || "—"),
          "نوبت‌ها: " + (metadata.turns ?? "—"),
          "فراخوانی ابزار: " + (metadata.tool_calls ?? "—"),
          "تعداد منابع: " + (metadata.context_passage_count ?? "—"),
        ].join(" · ");
        container.append(recordCard(
          (run.outcome || "unknown") + " · " + (run.run_id || "بدون شناسه"),
          "",
          (run.created_at || "زمان نامشخص") + " · " + details
        ));
      }
      output.textContent = runs.length
        ? "تعداد اجراهای ثبت‌شده: " + (result.count ?? runs.length) + " · فقط فرادادهٔ مجاز نمایش داده می‌شود."
        : "هنوز سابقه‌ای برای نمایش وجود ندارد.";
    } catch (error) {
      output.textContent = error.message;
      message("#workspace-message", error.message, "error");
    }
  }

  const proposalStatusLabels = {
    pending: "در انتظار بازبینی",
    approved: "تأیید شده؛ هنوز غیرفعال",
    rejected: "رد شده",
  };

  async function loadAgentProposalTools() {
    const container = $("#agent-proposal-tool-options");
    container.replaceChildren(element("p", "در حال دریافت فهرست ابزارهای ثبت‌شده…", "muted"));
    try {
      const tools = await api("/tools");
      container.replaceChildren();
      for (const tool of (Array.isArray(tools) ? tools : [])) {
        const label = element("label", undefined, "checkbox-row agent-proposal-tool-label");
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.name = "allowed_tools";
        checkbox.value = tool.name;
        const details = element("span", undefined, "agent-proposal-tool-copy");
        details.append(element("strong", tool.name));
        details.append(element("small",
          (tool.description || "بدون توضیح")
          + " · ریسک: " + (tool.risk_class || "نامشخص")
          + (tool.external_side_effect ? " · دارای اثر خارجی" : " · بدون اثر خارجی اعلام‌شده")
          + (Array.isArray(tool.required_permissions) && tool.required_permissions.length
            ? " · مجوزهای لازم: " + tool.required_permissions.join(", ")
            : "")
        ));
        label.append(checkbox, details);
        container.append(label);
      }
      if (!container.children.length) renderEmpty(container, "ابزار ثبت‌شده‌ای در دسترس نیست.");
    } catch (error) {
      renderEmpty(container, "دریافت فهرست ابزارها ناموفق بود: " + error.message);
      message("#agent-proposal-message", error.message, "error");
    }
  }

  function renderAgentProposal(record) {
    const card = recordCard(
      record.name || "عامل بدون شناسه",
      (record.description || "") + "\n\nدستورها: " + (record.instructions || "")
        + "\n\nدلیل: " + (record.rationale || ""),
      [
        proposalStatusLabels[record.status] || record.status || "وضعیت نامشخص",
        "حداکثر نوبت: " + (record.max_turns ?? "—"),
        "ابزارها: " + ((record.allowed_tools || []).join(", ") || "بدون ابزار"),
        record.created_at || "",
        "Activation: " + (record.activation_state || "unknown"),
      ].filter(Boolean).join(" · ")
    );
    if (record.status === "pending") {
      const actions = element("div", undefined, "agent-proposal-card-actions");
      const approve = element("button", "تأیید پیشنهاد (بدون فعال‌سازی)", "button button-secondary");
      approve.type = "button";
      approve.addEventListener("click", () => reviewAgentProposal(record, "approved"));
      const reject = element("button", "رد پیشنهاد", "button button-quiet");
      reject.type = "button";
      reject.addEventListener("click", () => reviewAgentProposal(record, "rejected"));
      actions.append(approve, reject);
      card.append(actions);
    }
    return card;
  }

  async function loadAgentProposals() {
    const container = $("#agent-proposal-list");
    try {
      const result = await api("/agent/proposals?limit=50");
      renderRecords(
        "#agent-proposal-list",
        result.proposals,
        renderAgentProposal,
        "هنوز پیشنهادی برای عامل‌ها ثبت نشده است."
      );
      return result;
    } catch (error) {
      renderEmpty(container, "دریافت پیشنهادها ناموفق بود: " + error.message);
      throw error;
    }
  }

  async function refreshAgentProposals() {
    const button = $("#agent-proposals-refresh");
    button.disabled = true;
    try {
      await Promise.all([loadAgentProposalTools(), loadAgentProposals()]);
      message("#agent-proposal-message", "فهرست ابزارها و پیشنهادهای متعلق به حساب فعلی به‌روزرسانی شد.", "success");
    } catch (error) {
      message("#agent-proposal-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function createAgentProposal(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity()) return;
    const button = $("#agent-proposal-submit");
    button.disabled = true;
    message("#agent-proposal-message", "در حال اعتبارسنجی و ثبت پیشنهاد…");
    const values = new FormData(form);
    const allowedTools = Array.from(
      form.querySelectorAll('input[name="allowed_tools"]:checked')
    ).map((input) => input.value);
    const payload = {
      name: String(values.get("name") || "").trim(),
      description: String(values.get("description") || "").trim(),
      instructions: String(values.get("instructions") || "").trim(),
      allowed_tools: allowedTools,
      max_turns: Number(values.get("max_turns") || 2),
      rationale: String(values.get("rationale") || "").trim(),
    };
    try {
      const created = await api("/agent/proposals", { method: "POST", body: payload });
      form.reset();
      await loadAgentProposals();
      message(
        "#agent-proposal-message",
        "پیشنهاد «" + created.name + "» ثبت شد و در انتظار بازبینی مالک است؛ عامل همچنان غیرفعال است.",
        "success"
      );
    } catch (error) {
      message("#agent-proposal-message", error.message, "error");
    } finally {
      button.disabled = false;
    }
  }

  async function reviewAgentProposal(record, decision) {
    const action = decision === "approved" ? "تأیید" : "رد";
    const warning = decision === "approved"
      ? "این کار فقط تصمیم بازبینی را ثبت می‌کند و عامل را فعال یا مجوز ابزارها را اعطا نمی‌کند."
      : "این پیشنهاد به وضعیت نهایی ردشده منتقل می‌شود.";
    if (!window.confirm("پیشنهاد «" + record.name + "» " + action + " شود؟\n" + warning)) return;
    try {
      await api("/agent/proposals/" + encodeURIComponent(record.proposal_id) + "/review", {
        method: "POST",
        body: { fingerprint: record.fingerprint, decision },
      });
      await loadAgentProposals();
      message("#agent-proposal-message", "تصمیم بازبینی ثبت شد؛ وضعیت فعال‌سازی همچنان غیرفعال است.", "success");
    } catch (error) {
      message("#agent-proposal-message", error.message, "error");
      await loadAgentProposals().catch(() => {});
    }
  }

  async function runAgent(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const output = $("#agent-run-result");
    output.textContent = "در حال اجرای عامل با محدودیت زمان و نوبت…";
    $("#agent-run-sources").replaceChildren();
    const providerMode = String(values.get("provider_mode") || "local");
    try {
      const result = await api("/agent/run", {
        method: "POST",
        body: {
          goal: String(values.get("goal") || ""),
          context_query: String(values.get("context_query") || "").trim() || null,
          provider_mode: providerMode,
          include_memory: form.elements.include_memory.checked,
          include_knowledge: form.elements.include_knowledge.checked,
          knowledge_freshness_policy: String(
            values.get("knowledge_freshness_policy") || "include_all"
          ),
          max_turns: Number(values.get("max_turns") || 3),
          max_output_tokens: Number(values.get("max_output_tokens") || 512),
        },
      });
      const execution = result.execution || {};
      const selected = execution.selected_provider || {};
      output.textContent = [
        "وضعیت: " + (execution.status || "نامشخص"),
        "حالت ارائه‌دهنده: " + result.provider_mode,
        "Provider: " + (selected.provider || "—"),
        "Model: " + (selected.model || "—"),
        "نوبت‌ها: " + (execution.turns ?? 0),
        "فراخوانی ابزارها: " + (execution.tool_calls ?? 0),
        "سیاست تازگی اسناد: " + result.knowledge_freshness_policy,
        "اسناد stale حذف‌شده: " + (result.excluded_stale_knowledge_count ?? 0),
        "اسناد بازبینی‌نشده حذف‌شده: " + (result.excluded_unreviewed_knowledge_count ?? 0),
        "",
        execution.answer || execution.error || "پاسخی تولید نشد.",
      ].join("\n");
      renderRecords(
        "#agent-run-sources",
        result.context_sources,
        (source) => recordCard(
          source.reference || "منبع بدون شناسه",
          source.source_ref || "",
          [
            source.trust_classification || "trust نامشخص",
            source.freshness_status || "freshness نامشخص",
            source.freshness_checked_at || "",
          ].filter(Boolean).join(" · ")
        ),
        "برای این درخواست منبعی بازیابی نشد."
      );
      message(
        "#workspace-message",
        execution.status === "completed" ? "اجرای عامل پایان یافت؛ هیچ انتشار یا اثر خارجی انجام نشد." : "اجرای عامل با وضعیت " + (execution.status || "نامشخص") + " پایان یافت.",
        execution.status === "completed" ? "success" : "error"
      );
    } catch (error) {
      output.textContent = error.message;
      message("#workspace-message", error.message, "error");
    }
  }

  $("#hardware-discovery-run").addEventListener("click", inspectHostHardware);

  $("#inference-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const inputText = String(new FormData(event.currentTarget).get("input_text") || "");
    const output = $("#inference-result");
    output.textContent = "در حال اجرای مدل محلی…";
    try {
      const result = await api("/models/generate", {
        method: "POST",
        body: { input_text: inputText },
      });
      output.textContent = `Provider: ${result.provider}\nModel: ${result.model}\n\n${result.output_text}`;
    } catch (error) {
      output.textContent = error.message;
    }
  });

  if (token) {
    setAuthenticated(true);
    refreshAll().catch((error) => message("#workspace-message", error.message, "error"));
  } else {
    setAuthenticated(false);
  }
})();
