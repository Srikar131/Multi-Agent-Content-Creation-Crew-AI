/* ====================================================================
   Atelier — front-end controller. Vanilla JS, no dependencies.
   ==================================================================== */

const $ = (sel) => document.querySelector(sel);

const els = {
  form: $("#run-form"),
  topic: $("#topic"),
  tone: $("#tone"),
  runBtn: $("#run-btn"),
  connDot: $("#conn-dot"),
  connLabel: $("#conn-label"),
  feed: $("#feed"),
  feedEmpty: $("#feed-empty"),
  outputs: $("#outputs"),
  phaseTag: $("#phase-tag"),
  phaseText: $("#phase-text"),
  roundBadge: $("#round-badge"),
  result: $("#result"),
  verdict: $("#verdict"),
  scoreNum: $("#score-num"),
  radial: $("#radial-value"),
  dims: $("#dims"),
  metrics: $("#metrics"),
  article: $("#article"),
  download: $("#download-btn"),
};

let lastResult = null;
const AGENT_LABEL = { researcher: "Researcher", writer: "Writer", editor: "Editor" };
const AGENT_ICON = { researcher: "🔍", writer: "✍️", editor: "🧐" };

/* ---- connection indicator ---------------------------------------- */
function setConn(state, label) {
  els.connDot.className = "dot" + (state ? " " + state : "");
  els.connLabel.textContent = label;
}

/* ---- pipeline state ---------------------------------------------- */
function setAgentState(agent, state) {
  const node = document.querySelector(`.agent-node[data-agent="${agent}"]`);
  if (!node) return;
  node.classList.remove("active", "done");
  if (state) node.classList.add(state);
  const stateEl = node.querySelector(".node-state");
  if (stateEl) stateEl.textContent = state === "active" ? "working" : state === "done" ? "done" : "idle";

  // animate the connector feeding into the active agent
  document.querySelectorAll(".connector").forEach((c) => c.classList.remove("flowing"));
  if (state === "active") {
    if (agent === "writer") document.querySelector('[data-link="r-w"]')?.classList.add("flowing");
    if (agent === "editor") document.querySelector('[data-link="w-e"]')?.classList.add("flowing");
  }
}

function resetPipeline() {
  ["researcher", "writer", "editor"].forEach((a) => setAgentState(a, null));
  document.querySelectorAll(".connector").forEach((c) => c.classList.remove("flowing"));
}

/* ---- live feed ---------------------------------------------------- */
function addFeed(who, what, kind = "") {
  if (els.feedEmpty) { els.feedEmpty.remove(); els.feedEmpty = null; }
  const line = document.createElement("div");
  line.className = "feed-line" + (kind ? " " + kind : "");
  const w = document.createElement("span");
  w.className = "who";
  w.textContent = who;
  const x = document.createElement("span");
  x.className = "what";
  x.textContent = what;
  line.append(w, x);
  els.feed.append(line);
  els.feed.scrollTop = els.feed.scrollHeight;
}

/* ---- agent output accordion -------------------------------------- */
function upsertOutput(agent, content, tag) {
  const id = `out-${agent}`;
  let item = document.getElementById(id);
  if (!item) {
    item = document.createElement("div");
    item.className = "out-item";
    item.id = id;
    item.innerHTML = `
      <div class="out-head">
        <span class="out-icon">${AGENT_ICON[agent] || "🤖"}</span>
        <span class="out-title">${AGENT_LABEL[agent] || agent}</span>
        <span class="out-tag"></span>
        <span class="out-chevron">›</span>
      </div>
      <div class="out-body"><div class="out-content"></div></div>`;
    item.querySelector(".out-head").addEventListener("click", () =>
      item.classList.toggle("open")
    );
    els.outputs.append(item);
  }
  item.querySelector(".out-tag").textContent = tag || "";
  item.querySelector(".out-content").innerHTML = mdToHtml(content);
}

/* ---- minimal, safe markdown renderer ----------------------------- */
function escapeHtml(s) {
  return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
}
function inlineMd(s) {
  return escapeHtml(s)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/(^|[^*])\*(?!\s)(.+?)\*/g, "$1<em>$2</em>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\[(.+?)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');
}
function mdToHtml(md) {
  const lines = (md || "").split("\n");
  let html = "";
  let inList = null; // 'ul' | 'ol'
  const closeList = () => { if (inList) { html += `</${inList}>`; inList = null; } };
  for (const raw of lines) {
    const line = raw.trimEnd();
    if (!line.trim()) { closeList(); continue; }
    let m;
    if ((m = line.match(/^###\s+(.*)/))) { closeList(); html += `<h3>${inlineMd(m[1])}</h3>`; }
    else if ((m = line.match(/^##\s+(.*)/))) { closeList(); html += `<h2>${inlineMd(m[1])}</h2>`; }
    else if ((m = line.match(/^#\s+(.*)/))) { closeList(); html += `<h1>${inlineMd(m[1])}</h1>`; }
    else if ((m = line.match(/^[-*]\s+(.*)/))) {
      if (inList !== "ul") { closeList(); html += "<ul>"; inList = "ul"; }
      html += `<li>${inlineMd(m[1])}</li>`;
    } else if ((m = line.match(/^\d+\.\s+(.*)/))) {
      if (inList !== "ol") { closeList(); html += "<ol>"; inList = "ol"; }
      html += `<li>${inlineMd(m[1])}</li>`;
    } else { closeList(); html += `<p>${inlineMd(line)}</p>`; }
  }
  closeList();
  return html;
}

/* ---- phase + round ----------------------------------------------- */
function showPhase(label, round) {
  els.phaseTag.hidden = false;
  els.phaseText.textContent = label;
  if (round) { els.roundBadge.hidden = false; els.roundBadge.textContent = `revision round ${round}`; }
}

/* ---- result rendering -------------------------------------------- */
function renderResult(ev) {
  lastResult = ev;
  els.result.hidden = false;

  // verdict
  els.verdict.className = "verdict " + (ev.passed ? "pass" : "cap");
  els.verdict.textContent = ev.passed
    ? `cleared the bar (${ev.quality_bar}+)`
    : `best of ${ev.rounds} round${ev.rounds > 1 ? "s" : ""}`;

  // radial score (animate dashoffset + count up)
  const circ = 2 * Math.PI * 52; // 327
  requestAnimationFrame(() => {
    els.radial.style.strokeDashoffset = String(circ * (1 - ev.score / 100));
    els.radial.style.stroke = ev.passed ? "var(--teal)" : "var(--accent)";
  });
  countUp(els.scoreNum, ev.score, 1100);

  // dimensions
  els.dims.innerHTML = "";
  Object.entries(ev.dimensions).forEach(([name, val]) => {
    const row = document.createElement("div");
    row.className = "dim";
    row.innerHTML = `
      <span class="dim-name">${name.replace("_", " ")}</span>
      <span class="dim-bar"><span class="dim-fill"></span></span>
      <span class="dim-val">${val}</span>`;
    els.dims.append(row);
    requestAnimationFrame(() => {
      const fill = row.querySelector(".dim-fill");
      fill.style.width = val + "%";
      if (val >= 85) fill.style.background = "var(--teal)";
      else if (val < 60) fill.style.background = "var(--accent)";
    });
  });

  // metrics
  const m = ev.metrics;
  const cards = [
    [m.words, "words"],
    [m.readability, "readability"],
    [m.reading_time_min + "m", "read time"],
    [ev.rounds, "rounds"],
  ];
  els.metrics.innerHTML = cards
    .map(([n, c]) => `<div class="metric"><div class="metric-num">${n}</div><div class="metric-cap">${c}</div></div>`)
    .join("");

  // article body
  const body = `<h1>${escapeHtml(ev.title)}</h1><div class="meta">${escapeHtml(ev.meta)}</div>${mdToHtml(ev.article)}`;
  els.article.innerHTML = body;

  els.result.scrollIntoView({ behavior: "smooth", block: "start" });
}

function countUp(el, target, dur) {
  const start = performance.now();
  function tick(now) {
    const p = Math.min(1, (now - start) / dur);
    const eased = 1 - Math.pow(1 - p, 3);
    el.textContent = Math.round(eased * target);
    if (p < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

/* ---- download ----------------------------------------------------- */
els.download.addEventListener("click", () => {
  if (!lastResult) return;
  const md = `# ${lastResult.title}\n\n*${lastResult.meta}*\n\n${lastResult.article}\n`;
  const slug = (els.topic.value || "article").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const blob = new Blob([md], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${slug || "article"}.md`;
  a.click();
  URL.revokeObjectURL(a.href);
});

/* ---- run ---------------------------------------------------------- */
function setRunning(on) {
  els.runBtn.disabled = on;
  els.runBtn.querySelector(".btn-label").textContent = on ? "Crew at work…" : "Run the crew";
}

els.form.addEventListener("submit", (e) => {
  e.preventDefault();
  const topic = els.topic.value.trim();
  if (!topic) { els.topic.focus(); return; }

  // reset UI
  els.feed.innerHTML = "";
  els.feedEmpty = null;
  els.outputs.innerHTML = "";
  els.result.hidden = true;
  els.roundBadge.hidden = true;
  resetPipeline();
  setRunning(true);
  setConn("run", "Connecting…");

  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws`);

  ws.onopen = () => {
    setConn("run", "Crew running");
    addFeed("system", `Dispatching crew · topic: "${topic}" · tone: ${els.tone.value}`, "system");
    ws.send(JSON.stringify({ topic, tone: els.tone.value }));
  };

  ws.onmessage = (msg) => {
    const ev = JSON.parse(msg.data);
    handleEvent(ev);
  };

  ws.onerror = () => { setConn("err", "Connection error"); setRunning(false); };

  ws.onclose = () => {
    setRunning(false);
    document.querySelectorAll(".agent-node.active").forEach((n) => { n.classList.remove("active"); });
    document.querySelectorAll(".connector").forEach((c) => c.classList.remove("flowing"));
    els.phaseTag.hidden = true;
  };
});

function handleEvent(ev) {
  switch (ev.type) {
    case "phase":
      showPhase(ev.label, ev.round);
      addFeed("system", `▸ ${ev.label}`, "system");
      break;
    case "agent":
      setAgentState(ev.agent, ev.status === "start" ? "active" : "done");
      addFeed(ev.agent, ev.status === "start" ? "started working" : "finished", "system");
      break;
    case "activity":
      addFeed(ev.agent, ev.text, ev.kind === "tool" ? "tool" : "thought");
      break;
    case "output":
      upsertOutput(ev.agent, ev.content, "draft");
      break;
    case "review":
      addFeed("editor", `scored ${ev.overall}/100 — ${ev.feedback.slice(0, 90)}…`, "");
      upsertOutput("editor", `**Round ${ev.round} — score ${ev.overall}/100**\n\n${ev.feedback}`, `round ${ev.round}`);
      break;
    case "complete":
      setConn("live", "Done");
      addFeed("system", `published · score ${ev.score}/100 · ${ev.rounds} round(s)`, "system");
      renderResult(ev);
      break;
    case "error":
      setConn("err", "Error");
      addFeed("system", `error: ${ev.message}`, "tool");
      break;
  }
}

/* ---- ambient particle field (solid dots, no gradient) ------------- */
(function particles() {
  const canvas = $("#particles");
  const ctx = canvas.getContext("2d");
  let w, h, pts;
  function resize() {
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    const count = Math.min(60, Math.floor((w * h) / 26000));
    pts = Array.from({ length: count }, () => ({
      x: Math.random() * w,
      y: Math.random() * h,
      vx: (Math.random() - 0.5) * 0.18,
      vy: (Math.random() - 0.5) * 0.18,
      r: Math.random() * 1.4 + 0.4,
    }));
  }
  function frame() {
    ctx.clearRect(0, 0, w, h);
    for (const p of pts) {
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > w) p.vx *= -1;
      if (p.y < 0 || p.y > h) p.vy *= -1;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255, 90, 54, 0.18)";
      ctx.fill();
    }
    requestAnimationFrame(frame);
  }
  resize();
  window.addEventListener("resize", resize);
  frame();
})();

/* ====================================================================
   Scheduler view
   ==================================================================== */
const sched = {
  topic: $("#s-topic"),
  tone: $("#s-tone"),
  runs: $("#s-runs"),
  interval: $("#s-interval"),
  form: $("#sched-form"),
  btn: $("#sched-btn"),
  list: $("#sched-list"),
  count: $("#sched-count"),
  history: $("#sched-history"),
  dlExcel: $("#dl-excel"),
};

let pollTimer = null;

/* tab switching */
document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    const view = tab.dataset.view;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t === tab));
    $("#view-studio").hidden = view !== "studio";
    $("#view-scheduler").hidden = view !== "scheduler";
    if (view === "scheduler") { refreshSchedules(); startPolling(); }
    else stopPolling();
  });
});

function startPolling() {
  if (pollTimer) return;
  pollTimer = setInterval(refreshSchedules, 4000);
}
function stopPolling() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null; }
}

/* load interval options */
fetch("/intervals").then((r) => r.json()).then((opts) => {
  sched.interval.innerHTML = opts
    .map((o) => `<option value="${o.key}">${o.label}</option>`)
    .join("");
  // default to a quick cadence so first-time users see it work fast
  sched.interval.value = "every_1_min";
}).catch(() => {});

/* create a schedule */
sched.form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const topic = sched.topic.value.trim();
  if (!topic) { sched.topic.focus(); return; }
  sched.btn.disabled = true;
  try {
    const res = await fetch("/schedules", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic,
        tone: sched.tone.value,
        interval: sched.interval.value,
        runs: parseInt(sched.runs.value, 10) || 1,
      }),
    });
    const data = await res.json();
    if (!data.ok) { alert(data.error || "Could not schedule."); }
    else { sched.topic.value = ""; refreshSchedules(); }
  } catch (err) {
    alert("Request failed: " + err.message);
  } finally {
    sched.btn.disabled = false;
  }
});

/* cancel */
async function cancelSchedule(sid) {
  await fetch(`/schedules/${sid}`, { method: "DELETE" });
  refreshSchedules();
}

/* download excel */
sched.dlExcel.addEventListener("click", () => {
  window.location.href = "/download/excel";
});

/* render */
async function refreshSchedules() {
  try {
    const [schedules, hist] = await Promise.all([
      fetch("/schedules").then((r) => r.json()),
      fetch("/history").then((r) => r.json()),
    ]);
    renderSchedules(schedules);
    renderHistory(hist);
  } catch (err) {
    /* server not ready / offline — ignore */
  }
}

function renderSchedules(items) {
  const active = items.filter((s) => s.status === "scheduled" || s.status === "running").length;
  sched.count.textContent = `${active} active · ${items.length} total`;
  if (!items.length) {
    sched.list.innerHTML = `<div class="feed-empty">Nothing scheduled yet.</div>`;
    return;
  }
  sched.list.innerHTML = items.map((s) => {
    const pct = Math.round((s.completed / s.total_runs) * 100);
    const done = s.completed >= s.total_runs;
    const canCancel = s.status === "scheduled" || s.status === "running";
    return `
      <div class="sched-card">
        <div class="sched-top">
          <span class="sched-topic">${escapeHtml(s.topic)}</span>
          <span class="sched-id">${s.id}</span>
          <span class="badge ${s.status}">${s.status}</span>
        </div>
        <div class="sched-meta">
          <span><b>${escapeHtml(s.tone)}</b></span>
          <span><b>${escapeHtml(s.interval_label)}</b></span>
          <span>next: <b>${escapeHtml(s.next_run || "—")}</b></span>
        </div>
        <div class="sched-progress">
          <span class="prog-bar"><span class="prog-fill ${done ? "done" : ""}" style="width:${pct}%"></span></span>
          <span class="prog-text">${s.completed}/${s.total_runs}</span>
          ${canCancel ? `<button class="sched-cancel" data-cancel="${s.id}">cancel</button>` : ""}
        </div>
      </div>`;
  }).join("");
  sched.list.querySelectorAll("[data-cancel]").forEach((b) =>
    b.addEventListener("click", () => cancelSchedule(b.dataset.cancel))
  );
}

function renderHistory(items) {
  if (!items.length) {
    sched.history.innerHTML = `<div class="feed-empty">Completed runs will appear here as they finish.</div>`;
    return;
  }
  sched.history.innerHTML = items.map((h) => {
    const ok = h.status === "ok";
    const time = (h.time || "").split(" ")[1] || h.time || "";
    const label = ok ? (h.title || "(untitled)") : (h.error || "error");
    const scoreCls = ok ? "ok" : "err";
    const score = ok ? (h.score ?? "–") : "fail";
    return `
      <div class="hist-row">
        <span class="hist-time">${escapeHtml(time)}</span>
        <span class="hist-title">${escapeHtml(label)}<br><span class="topic">${escapeHtml(h.topic || "")}</span></span>
        <span class="hist-score ${scoreCls}">${score}</span>
      </div>`;
  }).join("");
}

/* ---- health check on load ---------------------------------------- */
fetch("/health").then((r) => r.json()).then((d) => {
  if (!d.openai_key) { setConn("err", "OPENAI_API_KEY missing"); }
  else { setConn("live", "Ready"); }
}).catch(() => {});
