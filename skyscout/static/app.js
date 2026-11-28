/* SkyScout front end — no framework, no build step, no external requests. */
"use strict";

const $ = (s) => document.querySelector(s);
const $$ = (s) => Array.from(document.querySelectorAll(s));
const cache = new Map();
let boot = null;
let overview = null;
let renderToken = 0;

const state = {
  team: null, map: null, side: "defender", event: "", patch: "",
  player: "", agent: "", ability: "", phase: "", tab: "dossier",
};

const AGENT_COLORS = {
  jett: "#8fe3ff", raze: "#ff9f45", omen: "#a78bfa", viper: "#4ade80",
  cypher: "#fbbf24", sova: "#60a5fa", killjoy: "#facc15", chamber: "#f0c987",
  astra: "#c084fc", breach: "#fb923c", brimstone: "#f97316", fade: "#94a3b8",
  gekko: "#4ade80", harbor: "#22d3ee", iso: "#f472b6", kayo: "#38bdf8",
  "kay/o": "#38bdf8", neon: "#22d3ee", phoenix: "#fb7185", reyna: "#c084a8",
  sage: "#5eead4", skye: "#86efac", tejo: "#fb7185", vyse: "#f0abfc",
  waylay: "#fcd34d", deadlock: "#a5b4fc", clove: "#f9a8d4", vyse2: "#f0abfc",
};

const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
));

function agentColor(name) {
  if (!name) return "#64748b";
  if (AGENT_COLORS[name]) return AGENT_COLORS[name];
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `hsl(${h} 70% 65%)`;
}

async function api(path, params = {}) {
  const qs = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== "" && v !== null && v !== undefined) qs.set(k, v);
  }
  const url = qs.toString() ? `${path}?${qs}` : path;
  if (cache.has(url)) return cache.get(url);
  const res = await fetch(url);
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch (_) {}
    throw new Error(`${res.status} ${detail}`);
  }
  const data = await res.json();
  cache.set(url, data);
  return data;
}

function baseParams() {
  return { map: state.map, team_id: state.team, side: state.side, event: state.event, patch: state.patch };
}
function utilityParams() {
  return { ...baseParams(), player_id: state.player, agent: state.agent, ability: state.ability, phase: state.phase };
}

/* ------------------------------------------------------------------ boot */
async function init() {
  let health;
  try { health = await api("/api/health"); } catch (e) { health = { ok: false, error: String(e) }; }
  if (!health.ok) {
    $("#view").innerHTML = `<div class="empty">
      <h3>The scouting index is not built yet</h3>
      <p>${esc(health.error || "database missing")}</p>
      <p>Run <code>python -m skyscout.ingest</code> with <code>STL_DATA_DIR</code> pointing at the
      official GRID starter repository, then reload.</p></div>`;
    return;
  }
  boot = await api("/api/bootstrap");
  const c = boot.coverage || {};
  $("#coverage").innerHTML = [
    ["Games", c.games], ["Rounds", c.rounds], ["Casts", c.casts], ["Teams", c.teams],
  ].map(([k, v]) => `<span class="pill">${k} <b>${Number(v || 0).toLocaleString()}</b></span>`).join("");

  const teams = boot.teams || [];
  const opponents = teams.filter((t) => !/^cloud9/i.test(t.name));
  const c9 = boot.cloud9 || [];
  $("#team").innerHTML =
    `<optgroup label="Opponents">${opponents.map((t) =>
      `<option value="${esc(t.team_id)}">${esc(t.name)} · ${t.games}g</option>`).join("")}</optgroup>` +
    (c9.length ? `<optgroup label="Cloud9">${c9.map((t) =>
      `<option value="${esc(t.team_id)}">${esc(t.name)} · ${t.games}g</option>`).join("")}</optgroup>` : "");

  $("#event").innerHTML = `<option value="">All events</option>` +
    (boot.events || []).map((e) => `<option value="${esc(e)}">${esc(e)}</option>`).join("");
  $("#patch").innerHTML = `<option value="">All patches</option>` +
    (boot.patches || []).map((p) => `<option value="${esc(p)}">${esc(p)}</option>`).join("");

  const vct = ["Sentinels", "MIBR (1)", "NRG", "100 Thieves", "G2 Esports", "LOUD (1)", "FURIA", "Leviatan", "Evil Geniuses"];
  const preferred = opponents.find((t) => vct.includes(t.name)) ||
    opponents.slice().sort((a, b) => b.games - a.games)[0] || teams[0];
  state.team = preferred.team_id;

  bindControls();
  await selectTeam(state.team, true);
}

function bindControls() {
  $("#team").addEventListener("change", (e) => selectTeam(e.target.value, true));
  $("#map").addEventListener("change", async (e) => {
    state.map = e.target.value;
    await refreshOptions();
    render();
  });
  $("#side").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-v]");
    if (!b) return;
    $$("#side button").forEach((x) => x.classList.toggle("on", x === b));
    state.side = b.dataset.v;
    await refreshOptions();
    render();
  });
  $("#event").addEventListener("change", async (e) => {
    state.event = e.target.value;
    await refreshOptions();
    render();
  });
  $("#patch").addEventListener("change", async (e) => {
    state.patch = e.target.value;
    await refreshOptions();
    render();
  });
  $("#player").addEventListener("change", async (e) => {
    state.player = e.target.value;
    await refreshOptions();
    render();
  });
  $("#agent").addEventListener("change", async (e) => { state.agent = e.target.value; await refreshOptions(); render(); });
  $("#ability").addEventListener("change", (e) => { state.ability = e.target.value; render(); });
  $("#phase").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-v]");
    if (!b) return;
    $$("#phase .chip").forEach((x) => x.classList.toggle("on", x === b));
    state.phase = b.dataset.v;
    render();
  });
  $("#tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-tab]");
    if (!b) return;
    $$("#tabs button").forEach((x) => x.classList.toggle("on", x === b));
    state.tab = b.dataset.tab;
    render();
  });
  document.addEventListener("mousemove", (e) => {
    const target = e.target.closest("[data-tip]");
    const tip = $("#tip");
    if (!target) { tip.style.opacity = 0; return; }
    tip.innerHTML = target.getAttribute("data-tip");
    tip.style.opacity = 1;
    let x = e.clientX + 14, y = e.clientY + 14;
    if (x + 250 > window.innerWidth) x = e.clientX - 250;
    if (y + 90 > window.innerHeight) y = e.clientY - 90;
    tip.style.left = `${x}px`;
    tip.style.top = `${y}px`;
  });
  document.addEventListener("click", (e) => {
    const b = e.target.closest("[data-action]");
    if (!b) return;
    if (b.dataset.action === "print") window.print();
    if (b.dataset.action === "export") {
      const qs = new URLSearchParams({ map: state.map, team_id: state.team, side: state.side });
      if (state.event) qs.set("event", state.event);
      if (state.patch) qs.set("patch", state.patch);
      window.open(`/api/brief.md?${qs}`, "_blank");
    }
    if (b.dataset.action === "layer") {
      b.classList.toggle("on");
      const layer = b.dataset.layer;
      const svg = b.closest(".mapwrap").querySelector("svg");
      const nodes = svg.querySelectorAll(`.layer-${layer}`);
      const on = b.classList.contains("on");
      nodes.forEach((n) => { n.style.display = on ? "" : "none"; });
    }
  });
}

async function selectTeam(teamId, chooseMap) {
  state.team = teamId;
  const teamSelect = $("#team");
  if (teamSelect) teamSelect.value = teamId;
  state.player = ""; state.agent = ""; state.ability = "";
  try { overview = await api("/api/overview", { team_id: teamId }); } catch (_) { overview = null; }
  const maps = boot.maps || [];
  let map = null;
  if (chooseMap && overview && overview.maps && overview.maps.length) {
    const top = overview.maps.find((m) => maps.some((x) => x.map === m.map));
    if (top) map = top.map;
  }
  if (!map) map = maps.length ? maps[0].map : null;
  state.map = map;
  $("#map").innerHTML = maps.map((m) =>
    `<option value="${esc(m.map)}" ${m.map === map ? "selected" : ""}>${esc(m.label)} · ${m.games}g</option>`).join("");
  await refreshOptions();
  render();
}

async function refreshOptions() {
  if (!state.map) return;
  let opts;
  try {
    opts = await api("/api/options", {
      map: state.map, team_id: state.team, side: state.side,
      player_id: state.player, event: state.event, patch: state.patch,
    });
  } catch (_) { return; }

  const players = opts.players || [];
  if (!players.some((p) => String(p.id) === String(state.player))) state.player = "";
  $("#player").innerHTML = `<option value="">All players</option>` + players.map((p) =>
    `<option value="${esc(p.id)}" ${String(p.id) === String(state.player) ? "selected" : ""}>${esc(p.name)}</option>`).join("");

  const agents = opts.agents || [];
  if (!agents.some((a) => a.key === state.agent)) state.agent = "";
  $("#agent").innerHTML = `<option value="">All agents</option>` + agents.map((a) =>
    `<option value="${esc(a.key)}" ${a.key === state.agent ? "selected" : ""}>${esc(a.key)} · ${a.n}</option>`).join("");

  const abilities = opts.abilities || [];
  if (!abilities.some((a) => a.key === state.ability)) state.ability = "";
  $("#ability").innerHTML = `<option value="">All utility</option>` + abilities.map((a) =>
    `<option value="${esc(a.key)}" ${a.key === state.ability ? "selected" : ""}>${esc(a.key.replace(/-/g, " "))} · ${a.n}</option>`).join("");
}

/* ------------------------------------------------------------- components */
function confBadge(level, n) {
  return `<span class="conf ${esc(level)}"><i></i>${esc(level)}${n != null ? ` · n=${n}` : ""}</span>`;
}
function setSample(rounds, casts, confidence, label = "ability casts") {
  $("#sampleRounds").textContent = rounds == null ? "—" : Number(rounds).toLocaleString();
  $("#sampleCastsLabel").textContent = label;
  $("#sampleCasts").textContent = casts == null ? "—" : Number(casts).toLocaleString();
  $("#sampleHint").textContent = confidence || "—";
  const badge = $("#sampleConf");
  badge.className = `conf ${confidence || "low"}`;
  badge.innerHTML = `<i></i><span>${esc(confidence || "—")} confidence</span>`;
  $("#filterConf").className = `conf ${confidence || "low"}`;
  $("#filterConf").innerHTML = `<i></i><span>${esc(confidence || "")}</span>`;
}
function statTile(k, v, s) {
  return `<div class="card stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div>
    <div class="s">${esc(s || "")}</div></div>`;
}
function zoneBars(zones, warm) {
  if (!zones || !zones.length) return `<div class="empty" style="padding:24px">No zones in this sample.</div>`;
  const max = Math.max(...zones.map((z) => z.pct), 1);
  return `<div class="bars">${zones.slice(0, 8).map((z) => `
    <div class="bar ${warm ? "warm" : ""}" title="${esc(z.zone)}: ${z.n} (${z.pct}%)">
      <span class="name">${esc(z.zone)}</span>
      <span class="track"><span class="fill" style="width:${Math.max(2, (z.pct / max) * 100)}%"></span></span>
      <span class="val">${z.pct}%</span>
    </div>`).join("")}</div>`;
}
function barList(items, unit = "", cool) {
  if (!items || !items.length) return `<div class="empty" style="padding:20px">No data.</div>`;
  const max = Math.max(...items.map((i) => i.n), 1);
  return `<div class="bars">${items.slice(0, 9).map((i) => `
    <div class="bar ${cool ? "cool" : ""}">
      <span class="name">${esc(i.key || i.ability || i.zone || i.player_name)}</span>
      <span class="track"><span class="fill" style="width:${Math.max(2, (i.n / max) * 100)}%"></span></span>
      <span class="val">${Number(i.n).toLocaleString()}${unit}</span>
    </div>`).join("")}</div>`;
}
function timelineSVG(timeline) {
  if (!timeline || timeline.length < 2) return "";
  const W = 320, H = 64, pad = 6;
  const max = Math.max(...timeline.map((t) => t.n), 1);
  const xs = (t) => pad + (t / 115) * (W - pad * 2);
  const ys = (n) => H - pad - (n / max) * (H - pad * 2);
  const pts = timeline.map((p) => `${xs(p.t).toFixed(1)},${ys(p.n).toFixed(1)}`);
  const area = `M${xs(timeline[0].t).toFixed(1)},${H - pad} L${pts.join(" L")} L${xs(timeline[timeline.length - 1].t).toFixed(1)},${H - pad} Z`;
  return `<svg class="timeline" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
    <defs><linearGradient id="tlgrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#38bdf8" stop-opacity=".35"/><stop offset="1" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient></defs>
    <line class="axis" x1="${pad}" y1="${H - pad}" x2="${W - pad}" y2="${H - pad}"/>
    <path class="area" d="${area}"/><path class="line" d="M${pts.join(" L")}"/>
    <text x="${pad}" y="${H - 1}">0s</text><text x="${W / 2 - 8}" y="${H - 1}">60s</text><text x="${W - 24}" y="${H - 1}">120s</text>
  </svg>`;
}
function emptyState(text) {
  return `<div class="card empty"><h3>No sample for these filters</h3><p>${esc(text)}</p></div>`;
}

/* ------------------------------------------------------------------- map */
const RAMP = [[29, 78, 216], [6, 182, 212], [251, 191, 36], [249, 115, 22], [239, 68, 68]];
function rampColor(t, alpha) {
  const x = Math.max(0, Math.min(0.999, t)) * (RAMP.length - 1);
  const i = Math.floor(x), f = x - i;
  const a = RAMP[i], b = RAMP[Math.min(RAMP.length - 1, i + 1)];
  const r = Math.round(a[0] + (b[0] - a[0]) * f);
  const g = Math.round(a[1] + (b[1] - a[1]) * f);
  const bl = Math.round(a[2] + (b[2] - a[2]) * f);
  return `rgba(${r},${g},${bl},${alpha})`;
}
function hull(points) {
  if (points.length < 3) return [];
  const p = points.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower = [];
  for (const pt of p) { while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], pt) <= 0) lower.pop(); lower.push(pt); }
  const upper = [];
  for (let i = p.length - 1; i >= 0; i--) { const pt = p[i]; while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], pt) <= 0) upper.pop(); upper.push(pt); }
  upper.pop(); lower.pop();
  return lower.concat(upper);
}

function buildMap(d) {
  if (!d || !d.mapinfo || !d.sites) return `<div class="card empty"><h3>Map geometry unavailable</h3><p>No bomb plants recorded for this map.</p></div>`;
  const mi = d.mapinfo;
  const mw = Math.max(mi.max_x - mi.min_x, 1), mh = Math.max(mi.max_y - mi.min_y, 1);
  const W = 1000, H = Math.round((W * mh) / mw);
  const sx = (x) => ((x - mi.min_x) / mw) * W;
  const sy = (y) => ((y - mi.min_y) / mh) * H;
  const pr = (r) => (r / mw) * W;

  const cells = d.cells || [];
  const points = d.points || [];
  const lines = d.sightlines || [];
  const bins = d.bins || 46;
  const max = d.max || 1;

  const hullPts = cells.length
    ? cells.map(([bx, by]) => [((bx + .5) / bins) * mw + mi.min_x, ((by + .5) / bins) * mh + mi.min_y])
    : points.map((p) => [p.x, p.y]);
  const hp = hull(hullPts).map(([x, y]) => `${sx(x).toFixed(0)},${sy(y).toFixed(0)}`).join(" ");

  const heat = cells.map(([bx, by, n]) => {
    const t = Math.pow(n / max, 0.55);
    const x = (bx / bins) * W, y = (by / bins) * H;
    const w = W / bins + 0.8, h = H / bins + 0.8;
    return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${w.toFixed(1)}" height="${h.toFixed(1)}"
      fill="${rampColor(t, 0.10 + 0.85 * Math.sqrt(n / max))}" data-tip="<b>${n}</b> casts in this cell"/>`;
  }).join("");

  const sites = (d.sites || []).map((s) => `
    <g class="layer-sites">
      <circle cx="${sx(s.x).toFixed(0)}" cy="${sy(s.y).toFixed(0)}" r="${Math.max(24, pr(s.radius)).toFixed(0)}"
        fill="rgba(56,189,248,.055)" stroke="rgba(125,180,255,.45)" stroke-width="1.2" stroke-dasharray="5 5"/>
      <text x="${sx(s.x).toFixed(0)}" y="${(sy(s.y) + 6).toFixed(0)}" text-anchor="middle"
        font-size="22" font-weight="700" fill="rgba(210,232,255,.82)" font-family="ui-monospace, monospace">${esc(s.label)}</text>
      <text x="${sx(s.x).toFixed(0)}" y="${(sy(s.y) + 26).toFixed(0)}" text-anchor="middle"
        font-size="11" letter-spacing="2" fill="rgba(160,190,225,.55)">SITE</text>
    </g>`).join("");

  const spawn = (mi.att_spawn_x != null) ? `
    <g class="layer-sites">
      <path d="M${sx(mi.att_spawn_x) - 7},${sy(mi.att_spawn_y) + 8} L${sx(mi.att_spawn_x)},${sy(mi.att_spawn_y) - 7} L${sx(mi.att_spawn_x) + 7},${sy(mi.att_spawn_y) + 8} Z"
        fill="rgba(245,185,68,.75)"/>
      <text x="${sx(mi.att_spawn_x).toFixed(0)}" y="${(sy(mi.att_spawn_y) + 24).toFixed(0)}" text-anchor="middle"
        font-size="10" letter-spacing="1.5" fill="rgba(245,185,68,.75)">ATK SPAWN</text>
    </g>` : "";

  const dots = points.map((p) => `
    <circle cx="${sx(p.x).toFixed(1)}" cy="${sy(p.y).toFixed(1)}" r="${p.op ? 6 : 4.4}"
      fill="${agentColor(p.a)}" fill-opacity="${p.op ? 0.95 : 0.62}" stroke="rgba(4,8,14,.75)" stroke-width="1"
      data-tip="<b>${esc(p.p || "?")}</b> · ${esc(p.a || "?")}<br>${esc(p.w || "no primary")} · round ${p.r}"/>`).join("");

  const sightlines = lines.map((l) => `
    <g class="layer-lines">
      <line x1="${sx(l.x).toFixed(1)}" y1="${sy(l.y).toFixed(1)}" x2="${sx(l.vx).toFixed(1)}" y2="${sy(l.vy).toFixed(1)}"
        stroke="#ff5f6d" stroke-opacity=".38" stroke-width="1.4" stroke-dasharray="4 3"
        data-tip="<b>${esc(l.p || "OP")}</b> Operator kill · round ${l.r}"/>
      <circle cx="${sx(l.x).toFixed(1)}" cy="${sy(l.y).toFixed(1)}" r="4.2" fill="#ff5f6d" fill-opacity=".85"/>
      <circle cx="${sx(l.vx).toFixed(1)}" cy="${sy(l.vy).toFixed(1)}" r="3.2" fill="none" stroke="#ff9aa2" stroke-width="1.4"/>
    </g>`).join("");

  const hasHeat = cells.length > 0;
  return `<div class="mapwrap">
    <div class="toolbar">
      ${hasHeat ? `<button type="button" class="on" data-action="layer" data-layer="heat">Heat</button>` : ""}
      <button type="button" class="on" data-action="layer" data-layer="sites">Sites</button>
      ${points.length ? `<button type="button" class="on" data-action="layer" data-layer="dots">Players</button>` : ""}
      ${lines.length ? `<button type="button" class="on" data-action="layer" data-layer="lines">Sightlines</button>` : ""}
    </div>
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Tactical map schematic">
      <defs>
        <pattern id="mgrid" width="50" height="50" patternUnits="userSpaceOnUse">
          <path d="M50 0H0V50" fill="none" stroke="rgba(120,160,220,.06)" stroke-width="1"/>
        </pattern>
        <filter id="heatblur" x="-10%" y="-10%" width="120%" height="120%">
          <feGaussianBlur stdDeviation="5"/>
        </filter>
        <clipPath id="mapclip"><rect x="0" y="0" width="${W}" height="${H}"/></clipPath>
      </defs>
      <rect width="${W}" height="${H}" fill="#070c15"/>
      <rect width="${W}" height="${H}" fill="url(#mgrid)"/>
      ${hp ? `<polygon points="${hp}" fill="rgba(56,189,248,.022)" stroke="rgba(120,180,255,.12)"
        stroke-width="1.2" stroke-dasharray="7 7"/>` : ""}
      <g class="layer-heat" clip-path="url(#mapclip)" filter="url(#heatblur)">${heat}</g>
      ${sites}${spawn}
      <g class="layer-lines">${sightlines}</g>
      <g class="layer-dots">${dots}</g>
      <rect width="${W}" height="${H}" fill="none" stroke="rgba(120,160,220,.14)"/>
    </svg>
    <div class="caption">Schematic from GRID positions · not to scale</div>
    ${hasHeat ? `<div class="legend"><span>low</span><span class="ramp"></span><span>high</span></div>` : ""}
  </div>`;
}

/* ----------------------------------------------------------------- views */
async function render() {
  const token = ++renderToken;
  $("#view").innerHTML = `<div class="loading">Reading the data</div>`;
  try {
    if (state.tab === "dossier") await renderDossier(token);
    else if (state.tab === "utility") await renderUtility(token);
    else if (state.tab === "setups") await renderSetups(token);
    else if (state.tab === "operator") await renderOperator(token);
    else if (state.tab === "compare") await renderCompare(token);
  } catch (e) {
    if (token !== renderToken) return;
    $("#view").innerHTML = `<div class="card empty"><h3>Could not load this view</h3><p>${esc(e.message || e)}</p></div>`;
  }
}

function hero(teamName, mapLabel, side, kicker, headline, summary, actions = true) {
  return `<div class="hero">
    <div>
      <div class="kicker">${esc(kicker)}</div>
      <h1>${esc(headline)}</h1>
      <p>${esc(summary)}</p>
    </div>
    ${actions ? `<div class="actions">
      <button type="button" class="btn" data-action="print">Print brief</button>
      <button type="button" class="btn primary" data-action="export">Export .md</button>
    </div>` : ""}
  </div>`;
}

async function renderDossier(token) {
  const [data, crew] = await Promise.all([
    api("/api/brief", baseParams()),
    api("/api/personnel", baseParams()),
  ]);
  if (token !== renderToken) return;
  setSample(data.sample.rounds, data.sample.casts, data.confidence);
  const team = data.team.name, mapLabel = data.map_label;
  const sideWord = data.side === "defender" ? "defence" : "attack";
  const zones = data.zones || [];
  const opSection = data.sections.find((s) => s.id === "operator");
  const opText = opSection && opSection.findings.length ? opSection.findings[0].stat : "—";
  const topZone = zones[0];

  const sections = data.sections.map((s) => `
    <section class="card panel">
      <h2>${esc(s.title)}</h2>
      ${s.findings.map((f) => `<div class="finding"><p>${esc(f.text)}</p>
        <div class="meta">${confBadge(f.confidence, f.n)}${f.stat ? `<span>${esc(f.stat)}</span>` : ""}</div></div>`).join("")}
    </section>`).join("");

  const counters = data.counters.map((c, i) => `
    <div class="counter"><div class="num">COUNTER ${String(i + 1).padStart(2, "0")}</div>
      <h4>${esc(c.title)}</h4><p>${esc(c.text)}</p><div class="n">based on n=${c.n}</div></div>`).join("");

  const sideStats = (overview && overview.sides || []).map((s) =>
    `${s.side === "attacker" ? "ATK" : "DEF"} ${s.pct}%`).join(" · ");

  $("#view").innerHTML = `
    ${hero(team, mapLabel, data.side, `Match prep · ${team} · ${mapLabel} · ${sideWord}`,
      data.headline, data.summary)}
    <div class="grid three" style="margin-bottom:14px">
      ${statTile("Rounds analysed", data.sample.rounds ?? 0, `${sideWord} side`)}
      ${statTile("Utility casts", Number(data.sample.casts || 0).toLocaleString(), "with exact position")}
      ${statTile("OP rounds", data.sample.op_rounds ?? 0, `${data.sample.op_kills ?? 0} Operator kills`)}
    </div>
    <div class="masonry" style="margin-bottom:14px">${sections}</div>
    <div class="card panel" style="margin-bottom:14px">
      <h2>Counter call sheet <span class="n">what we do about it</span></h2>
      <div class="callsheet">${counters}</div>
    </div>
    <div class="grid two">
      <section class="card panel"><h2>Where their utility lands</h2>${zoneBars(zones)}</section>
      <section class="card panel"><h2>Team form in this dataset</h2>
        <div class="kv">
          <span class="k">Rounds won by side</span><span class="v">${esc(sideStats || "—")}</span>
          <span class="k">Operator kills in scope</span><span class="v">${esc(opText || "—")}</span>
          <span class="k">Most played map</span><span class="v">${esc((overview && overview.maps && overview.maps[0] && overview.maps[0].label) || "—")}</span>
          <span class="k">Sample confidence</span><span class="v">${esc(data.confidence)}</span>
        </div>
        <h2 style="margin-top:16px">Agent pool</h2>
        <div class="agentpool">${(overview && overview.agents || []).slice(0, 10).map((a) =>
          `<span class="agentpill"><i style="background:${agentColor(a.key)}"></i>${esc(a.key)} <b>${a.n}</b></span>`).join("") || "<span class='k'>No data</span>"}</div>
      </section>
    </div>
    <section class="card panel" style="margin-top:14px">
      <h2>Personnel <span class="n">who does what, on this map and side</span></h2>
      ${(crew && crew.length) ? `<table class="tbl">
        <thead><tr><th>Player</th><th>Main agent</th><th>Utility concentrates in</th><th>Share</th><th>OP rounds</th><th>OP hold</th></tr></thead>
        <tbody>${crew.map((p) => `<tr>
          <td class="who">${esc(p.name)}</td>
          <td><span class="ag"><i style="background:${agentColor(p.agent)}"></i>${esc(p.agent || "—")}</span></td>
          <td>${esc(p.zone || "—")}</td>
          <td class="num">${p.zone_pct}%</td>
          <td class="num">${p.op_rounds}</td>
          <td>${esc(p.op_zone || "—")}</td>
        </tr>`).join("")}</tbody>
      </table>` : `<div class="empty" style="padding:18px">No personnel sample in this slice.</div>`}
    </section>`;
}

async function renderUtility(token) {
  const data = await api("/api/heatmap", utilityParams());
  if (token !== renderToken) return;
  setSample(data.rounds, data.n, data.confidence);
  if (!data.n) {
    $("#view").innerHTML = hero("", data.label, state.side, "Utility map", `${data.label}: no casts in this slice`,
      "Loosen the filters or pick another map.", false) + emptyState("Try clearing player, agent, ability or phase.");
    return;
  }
  const topZone = (data.zones || [])[0];
  const topSite = (data.site_totals || [])[0];
  $("#view").innerHTML = `
    ${hero("", data.label, state.side, `Utility map · ${data.label} · ${state.side === "defender" ? "defence" : "attack"}`,
      topSite ? `The ${topSite.site} side takes ${topSite.pct}% of their utility` : `${topZone ? topZone.zone : "—"} takes ${topZone ? topZone.pct : 0}% of their utility`,
      `${Number(data.n).toLocaleString()} positioned casts over ${data.rounds} rounds. Every cell is a real cast, not an estimate.`, false)}
    <div class="grid three" style="margin-bottom:14px">
      ${statTile("Casts", Number(data.n).toLocaleString(), `${data.rounds} rounds`)}
      ${statTile("Hottest zone", topZone ? `${topZone.pct}%` : "—", topZone ? topZone.zone : "—")}
      ${statTile("Confidence", data.confidence, `n=${data.n}`)}
    </div>
    <div class="grid map">
      ${buildMap(data)}
      <div class="grid" style="gap:14px">
        <section class="card panel"><h2>Where it lands <span class="n">${data.n} casts</span></h2>${zoneBars(data.zones, true)}</section>
        <section class="card panel"><h2>Who casts it</h2>${barList(data.players.map((p) => ({ key: playerName(p.key), n: p.n })))}</section>
        <section class="card panel"><h2>Utility mix</h2>${barList(data.abilities.map((a) => ({ key: a.key.replace(/-/g, " "), n: a.n })), "", true)}</section>
        <section class="card panel"><h2>When they cast it</h2>${timelineSVG(data.timeline)}</section>
      </div>
    </div>`;
}

function playerName(id) {
  const p = (boot.players || []).find((x) => String(x.player_id) === String(id));
  return p ? p.player_name : id;
}

async function renderSetups(token) {
  const data = await api("/api/setups", utilityParams());
  if (token !== renderToken) return;
  setSample(data.rounds, data.n, data.confidence, "player positions");
  if (!data.n) {
    $("#view").innerHTML = hero("", data.label, state.side, "Buy-end setups", `${data.label}: no setups in this slice`,
      "Loosen the filters or pick another map.", false) + emptyState("Try clearing player, agent or phase.");
    return;
  }
  const stacks = (data.stacks || []).map((s) => ({ key: s.zone, n: s.n }));
  $("#view").innerHTML = `
    ${hero("", data.label, state.side, `Buy-end setups · ${data.label} · ${state.side === "defender" ? "defence" : "attack"}`,
      `${Number(data.n).toLocaleString()} player positions at the end of buy time`,
      `${data.rounds} rounds. This is where they actually stand when the barriers drop — the shape behind the utility.`, false)}
    <div class="grid map">
      ${buildMap(data)}
      <div class="grid" style="gap:14px">
        <section class="card panel"><h2>Stack tells <span class="n">3+ in one zone</span></h2>${zoneBars(data.stacks, true)}</section>
        <section class="card panel"><h2>Buy economy</h2>${barList(data.weapons.map((w) => ({ key: w.key, n: w.n })), "", true)}</section>
        <section class="card panel"><h2>Likely Operator holders</h2>${barList(data.op_players)}</section>
      </div>
    </div>`;
}

async function renderOperator(token) {
  const data = await api("/api/operator", { ...baseParams(), player_id: state.player });
  if (token !== renderToken) return;
  const s = data.stats;
  setSample(s.op_rounds, s.op_kills, data.confidence, "OP kills");
  $("#view").innerHTML = `
    ${hero("", data.label, state.side, `Operator profiler · ${data.label} · ${state.side === "defender" ? "defence" : "attack"}`,
      `${s.op_rounds} Operator rounds, ${s.op_kills} OP kills`,
      "Red lines are actual Operator kill sightlines: the shooter's position to the victim's. Hover any line for the player and round.", false)}
    <div class="grid three" style="margin-bottom:14px">
      ${statTile("OP rounds", s.op_rounds, "rounds with an Operator bought")}
      ${statTile("OP kills", s.op_kills, `${s.kills_per_op_round} per OP round`)}
      ${statTile("Median kill range", s.median_kill_distance_m != null ? `${s.median_kill_distance_m} m` : "—", "shooter to victim")}
    </div>
    <div class="grid map">
      ${buildMap({ ...data, points: data.holds.map((h) => ({ ...h, w: "Operator", op: 1 })) })}
      <div class="grid" style="gap:14px">
        <section class="card panel"><h2>Where they hold</h2>${zoneBars(data.hold_zones, true)}</section>
        <section class="card panel"><h2>Where they kill from</h2>${zoneBars(data.kill_zones)}</section>
        <section class="card panel"><h2>Main holders</h2>${barList(data.players)}</section>
        <section class="card panel"><h2>OP round win rate</h2>
          ${s.win_rate ? `<div class="stat" style="padding:0"><div class="v">${s.win_rate.pct}%</div>
            <div class="s">${s.win_rate.won} of ${s.win_rate.rounds} Operator rounds won</div></div>`
            : `<div class="s">No team filter applied.</div>`}
        </section>
      </div>
    </div>`;
}

async function renderCompare(token) {
  const c9 = (boot.cloud9 || [])[0];
  if (!c9) { $("#view").innerHTML = emptyState("Cloud9 is not present in this dataset."); return; }
  const data = await api("/api/compare", { map: state.map, side: state.side, team_a: state.team, team_b: c9.team_id });
  if (token !== renderToken) return;
  setSample(data.a.rounds, data.a.casts, data.a.rounds >= 100 ? "high" : data.a.rounds >= 30 ? "medium" : "low", "utility casts");
  const teamName = teamLabel(state.team);
  const zones = data.zones || [];
  const maxpct = Math.max(...zones.flatMap((z) => [z.a, z.b]), 1);
  $("#view").innerHTML = `
    ${hero("", boot.maps.find((m) => m.map === state.map)?.label || state.map, state.side,
      `Head to head · ${teamName} vs ${c9.name} · ${state.side === "defender" ? "defence" : "attack"}`,
      `${teamName} vs Cloud9, same map and side`,
      "Same filters, two teams. Bars are each team's share of utility casts in that zone.", false)}
    <div class="grid two">
      <section class="card panel"><h2>Zone share — utility casts</h2>
        <div class="bars">${zones.map((z) => `
          <div style="margin-bottom:9px">
            <div class="bar"><span class="name">${esc(z.zone)}</span>
              <span class="track"><span class="fill" style="width:${(z.a / maxpct) * 100}%;background:linear-gradient(90deg,#f5b944,#ff7a45)"></span></span>
              <span class="val">${z.a}%</span></div>
            <div class="bar" style="margin-top:4px"><span class="name"></span>
              <span class="track"><span class="fill" style="width:${(z.b / maxpct) * 100}%"></span></span>
              <span class="val">${z.b}%</span></div>
          </div>`).join("")}</div>
        <div class="meta" style="display:flex;gap:14px;font-size:11px;color:var(--muted)">
          <span style="color:#f5b944">■ ${esc(teamName)}</span><span style="color:var(--sky)">■ ${esc(c9.name)}</span></div>
      </section>
      <section class="card panel"><h2>Profiles</h2>
        <div class="kv">
          <span class="k">Utility casts — ${esc(teamName)}</span><span class="v">${data.a.casts} (${data.a.rounds} rounds)</span>
          <span class="k">Utility casts — ${esc(c9.name)}</span><span class="v">${data.b.casts} (${data.b.rounds} rounds)</span>
          <span class="k">OP rounds — ${esc(teamName)}</span><span class="v">${data.a.op_rounds}${data.a.rounds ? ` (${Math.round(100 * data.a.op_rounds / data.a.rounds)}%)` : ""}</span>
          <span class="k">OP rounds — ${esc(c9.name)}</span><span class="v">${data.b.op_rounds}${data.b.rounds ? ` (${Math.round(100 * data.b.op_rounds / data.b.rounds)}%)` : ""}</span>
          <span class="k">OP kills — ${esc(teamName)}</span><span class="v">${data.a.op_kills}</span>
          <span class="k">OP kills — ${esc(c9.name)}</span><span class="v">${data.b.op_kills}</span>
        </div>
        <h2 style="margin-top:16px">${esc(teamName)} agents</h2>
        <div class="agentpool">${(data.a.agents || []).map((a) =>
          `<span class="agentpill"><i style="background:${agentColor(a.key)}"></i>${esc(a.key)} <b>${a.n}</b></span>`).join("") || "—"}</div>
        <h2 style="margin-top:16px">${esc(c9.name)} agents</h2>
        <div class="agentpool">${(data.b.agents || []).map((a) =>
          `<span class="agentpill"><i style="background:${agentColor(a.key)}"></i>${esc(a.key)} <b>${a.n}</b></span>`).join("") || "—"}</div>
      </section>
    </div>`;
}

function teamLabel(id) {
  const t = (boot.teams || []).find((x) => String(x.team_id) === String(id));
  return t ? t.name : id;
}

init().catch((e) => {
  $("#view").innerHTML = `<div class="card empty"><h3>Startup failed</h3><p>${esc(e.message || e)}</p></div>`;
});
