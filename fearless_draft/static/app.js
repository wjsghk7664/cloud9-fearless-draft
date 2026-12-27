let CHAMPIONS = [];
let CHAMP_MAP = {};
let TEAMS = {};
let SAMPLE_OE_CSV = "";
let SAMPLE_SCRIM_CSV = "";
let SAMPLE_GRID_JSON = "";
let STATE = null;
let ACTIVE_ROLE = "ALL";
let CLOCK_SEC = 30;
let CLOCK_HANDLE = null;
let TOAST_TIMER = null;

const $ = (id) => document.getElementById(id);

const ROLE_SVGS = {
  TOP: `<svg width="11" height="11" viewBox="0 0 12 12"><path d="M1 1h10v2.5H3.5V11H1V1z" fill="currentColor"/><rect x="6" y="6" width="5" height="5" fill="currentColor" opacity="0.28"/></svg>`,
  JGL: `<svg width="11" height="11" viewBox="0 0 12 12"><path d="M6 1L8.2 5.5 11 4.2 8.8 11H3.2L1 4.2 3.8 5.5 6 1z" fill="currentColor"/></svg>`,
  MID: `<svg width="11" height="11" viewBox="0 0 12 12"><path d="M1.5 10.5L10.5 1.5" stroke="currentColor" stroke-width="2.4"/><rect x="1" y="1" width="3.5" height="3.5" fill="currentColor" opacity="0.28"/><rect x="7.5" y="7.5" width="3.5" height="3.5" fill="currentColor" opacity="0.28"/></svg>`,
  BOT: `<svg width="11" height="11" viewBox="0 0 12 12"><path d="M11 11H1V8.5h7.5V1H11v10z" fill="currentColor"/><rect x="1" y="1" width="5" height="5" fill="currentColor" opacity="0.28"/></svg>`,
  SUP: `<svg width="11" height="11" viewBox="0 0 12 12"><path d="M6 1l4.5 2.5v3.2C10.5 9.2 8.4 10.8 6 11.5 3.6 10.8 1.5 9.2 1.5 6.7V3.5L6 1z" fill="currentColor"/></svg>`,
};

function showToast(message, isOk = false) {
  const el = $("toastStrip");
  el.textContent = message;
  el.className = "toast-strip" + (isOk ? " ok" : "");
  if (TOAST_TIMER) clearTimeout(TOAST_TIMER);
  TOAST_TIMER = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function api(url, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function switchTab(tabKey) {
  document.querySelectorAll(".nav-tab").forEach((t) => {
    t.classList.toggle("active", t.dataset.tab === tabKey);
  });
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("active", p.id === `tab-${tabKey}`);
  });
}

function toggleThemeMode() {
  const html = document.documentElement;
  const isStage = html.getAttribute("data-theme") === "stage";
  html.setAttribute("data-theme", isStage ? "paper" : "stage");
  html.setAttribute("data-mode", isStage ? "light" : "dark");
  $("btnTheme").textContent = isStage ? "Stage Dark" : "Archival Paper";
}

function resetStageClock() {
  CLOCK_SEC = 30;
  $("clockDisplay").textContent = "30s";
  $("clockBox").classList.remove("urgent");
}

function toggleStageClock() {
  if (CLOCK_HANDLE) {
    clearInterval(CLOCK_HANDLE);
    CLOCK_HANDLE = null;
    $("btnClockToggle").textContent = "START";
    return;
  }
  $("btnClockToggle").textContent = "PAUSE";
  CLOCK_HANDLE = setInterval(() => {
    if (!STATE || STATE.is_game_draft_complete) return;
    CLOCK_SEC = Math.max(0, CLOCK_SEC - 1);
    $("clockDisplay").textContent = `${CLOCK_SEC}s`;
    $("clockBox").classList.toggle("urgent", CLOCK_SEC <= 8);
  }, 1000);
}

function populateTeamSelects() {
  const bSel = $("blueTeamSelect");
  const rSel = $("redTeamSelect");
  bSel.innerHTML = "";
  rSel.innerHTML = "";
  Object.values(TEAMS).forEach((t) => {
    bSel.add(new Option(t.name, t.id));
    rSel.add(new Option(t.name, t.id));
  });
  bSel.value = STATE.blue_team_id;
  rSel.value = STATE.red_team_id;
}

function renderSeriesRibbon() {
  const strip = $("seriesStrip");
  strip.innerHTML = "";
  let bw = 0;
  let rw = 0;
  for (let g = 1; g <= 5; g++) {
    const rec = STATE.completed_games.find((x) => x.game_number === g);
    const pill = document.createElement("div");
    pill.className = "game-pill";
    if (rec) {
      if (rec.winner === "BLUE") bw++;
      else rw++;
      pill.classList.add(rec.winner === "BLUE" ? "done-blue" : "done-red");
      pill.textContent = `G${g}:${rec.winner[0]}`;
    } else if (g === STATE.current_game) {
      pill.classList.add("active");
      pill.textContent = `G${g}`;
    } else {
      pill.textContent = `G${g}`;
    }
    strip.appendChild(pill);
  }
  $("seriesScoreLabel").textContent = `SERIES ${bw} — ${rw}`;
  const lockedCount = Object.keys(STATE.fearless_locked.BLUE || {}).length;
  $("vaultCountBadge").textContent = String(lockedCount);
  $("vaultTotalLbl").textContent = `${lockedCount} LOCKED`;
}

function renderSideRail(side) {
  const isBlue = side === "BLUE";
  const bans = isBlue ? STATE.blue_bans : STATE.red_bans;
  const picks = isBlue ? STATE.blue_picks : STATE.red_picks;
  const comp = isBlue ? STATE.analysis.blue_comp : STATE.analysis.red_comp;
  const profile = isBlue ? STATE.analysis.blue_profile : STATE.analysis.red_profile;
  const roster = profile.roster || {};
  const turn = STATE.current_turn;

  const banEl = $(isBlue ? "blueBans" : "redBans");
  banEl.innerHTML = "";
  for (let i = 0; i < 5; i++) {
    const cell = document.createElement("div");
    cell.className = "ban-cell";
    const cid = bans[i];
    if (cid) {
      cell.classList.add("filled");
      cell.title = CHAMP_MAP[cid].name;
      cell.textContent = CHAMP_MAP[cid].code;
    } else {
      if (i === bans.length && turn && turn.side === side && turn.action === "BAN") {
        cell.classList.add("active-turn");
      }
      cell.textContent = `${isBlue ? "BB" : "RB"}${i + 1}`;
    }
    banEl.appendChild(cell);
  }

  const champToRole = {};
  Object.entries(comp.role_assignment || {}).forEach(([r, cid]) => (champToRole[cid] = r));

  const pickEl = $(isBlue ? "bluePicks" : "redPicks");
  pickEl.innerHTML = "";
  for (let i = 0; i < 5; i++) {
    const cid = picks[i];
    const slotCode = `${isBlue ? "B" : "R"}${i + 1}`;
    const row = document.createElement("div");
    row.className = "pick-row";
    if (!cid && i === picks.length && turn && turn.side === side && turn.action === "PICK") {
      row.classList.add("active-turn");
    }
    if (cid) {
      row.classList.add(isBlue ? "filled-blue" : "filled-red");
      const ch = CHAMP_MAP[cid];
      const role = champToRole[cid] || ch.roles[0];
      const pname = roster[role] || role;
      row.innerHTML = `
        <div class="pick-left">
          <span class="slot-badge">${slotCode}</span>
          <span class="champ-monogram">${ch.code}</span>
          <div class="pick-meta">
            <span class="pick-champ-name">${ch.name}</span>
            <span class="pick-player">${pname}</span>
          </div>
        </div>
        <span class="role-chip">${ROLE_SVGS[role] || ""}${role}</span>
      `;
    } else {
      row.innerHTML = `
        <div class="pick-left">
          <span class="slot-badge">${slotCode}</span>
          <span class="mono-muted">OPEN SLOT</span>
        </div>
        <span class="role-chip">—</span>
      `;
    }
    pickEl.appendChild(row);
  }

  const compEl = $(isBlue ? "blueCompBox" : "redCompBox");
  const r = comp.radar || {};
  const dmg = comp.damage_split || { ad: 0, ap: 0, true: 0 };
  const adPct = Math.round(dmg.ad * 100);
  const apPct = Math.round(dmg.ap * 100);
  const trPct = Math.round(dmg.true * 100);
  const fillCls = isBlue ? "stat-fill-blue" : "stat-fill-red";
  const rows = [
    ["Engage", r.engage || 0],
    ["Frontline", r.frontline || 0],
    ["Early Prio", r.early_prio || 0],
    ["Waveclear", r.waveclear || 0],
    ["Scaling", r.scaling || 0],
  ];
  let html = `
    <div class="block-head" style="margin-bottom:4px;">
      <span class="micro-lbl">IDENTITY · ${(comp.dominant_archetype || "pending").toUpperCase()}</span>
      <span class="mono-muted">AD ${adPct} / AP ${apPct}</span>
    </div>
    <div class="dmg-bar" title="Damage Split: AD ${adPct}% / AP ${apPct}% / True ${trPct}%">
      <div class="dmg-ad" style="width:${adPct}%"></div>
      <div class="dmg-ap" style="width:${apPct}%"></div>
      <div class="dmg-true" style="width:${trPct}%"></div>
    </div>
  `;
  rows.forEach(([lbl, val]) => {
    const pct = Math.round(val * 100);
    html += `<div class="stat-line">
      <span class="stat-lbl">${lbl}</span>
      <div class="stat-bar"><div class="${fillCls}" style="width:${pct}%"></div></div>
      <span class="stat-num">${pct}</span>
    </div>`;
  });
  (comp.warnings || []).forEach((w) => {
    html += `<div class="comp-warn">${w}</div>`;
  });
  compEl.innerHTML = html;
}

function renderRecommendations() {
  const list = $("recList");
  const recs = STATE.analysis.recommendations || [];
  if (!recs.length) {
    list.innerHTML = `<div class="mono-muted" style="grid-column:1/-1;padding:10px 0;">Draft complete (20/20). Record Game ${STATE.current_game} winner above to lock 10 champions into the Bo5 Fearless vault.</div>`;
    return;
  }
  list.innerHTML = "";
  recs.forEach((rec, idx) => {
    const card = document.createElement("button");
    card.className = "rec-card" + (idx === 0 ? " rank-1" : "");
    const hr = rec.hold_risk || { level: "NEUTRAL", label: "" };
    const hrHtml = hr.level !== "NEUTRAL" ? `<div class="hold-tag hold-${hr.level}">${hr.label}</div>` : "";
    card.innerHTML = `
      <div class="rec-row1">
        <span class="rec-rank">[${idx + 1}] ${rec.code}</span>
        <span class="rec-score">${rec.score >= 0 ? "+" : ""}${rec.score.toFixed(2)}</span>
      </div>
      <div class="rec-name">${rec.name}</div>
      <div class="rec-roles">${rec.roles.join("/")}${rec.is_flex ? " · FLEX" : ""}</div>
      <div class="rec-why">${rec.reason}</div>
      ${hrHtml}
    `;
    card.onclick = () => doAction(rec.champion_id);
    list.appendChild(card);
  });
}

function renderActiveEdges() {
  const strip = $("activeEdgesStrip");
  const edges = STATE.analysis.active_edges || { counters: [], synergies: [] };
  const items = [];
  (edges.counters || []).forEach((c) => {
    const stat = c.games > 0 ? ` · ${Math.round(c.empirical_wr * 100)}% WR (n=${c.games})` : "";
    items.push(`<span class="edge-chip ${c.side.toLowerCase()}" title="2026 pro lane matchup${stat}"><strong>COUNTER</strong> ${c.winner} &gt; ${c.loser} (+${(c.weight * 100).toFixed(1)}%${c.games > 0 ? ` · n=${c.games}` : ""})</span>`);
  });
  (edges.synergies || []).forEach((s) => {
    const stat = s.games > 0 ? ` · ${Math.round(s.empirical_wr * 100)}% WR (n=${s.games})` : "";
    items.push(`<span class="edge-chip ${s.side.toLowerCase()}" title="2026 pro duo synergy${stat}"><strong>SYNERGY</strong> ${s.a} + ${s.b} (+${(s.weight * 100).toFixed(1)}%${s.games > 0 ? ` · n=${s.games}` : ""})</span>`);
  });
  if (!items.length) {
    strip.innerHTML = `<span class="micro-lbl" style="color:var(--ink-3);">ACTIVE BOARD EDGES // Lock Phase-1 picks to reveal live 2026 pro counters &amp; comp synergies.</span>`;
    return;
  }
  strip.innerHTML = `<span class="micro-lbl" style="margin-right:4px;">LIVE EDGES:</span>` + items.join("");
}

function renderPhase2Threats() {
  const el = $("threatStrip");
  const list = STATE.analysis.phase2_threats || [];
  if (!list.length) {
    el.innerHTML = `<span class="micro-lbl" style="color:var(--ink-3);">ENEMY BAN PREDICTOR // All roles filled.</span>`;
    return;
  }
  el.innerHTML =
    `<span class="micro-lbl" style="margin-right:4px;">INCOMING TARGET BAN THREATS:</span>` +
    list
      .map(
        (t) => `<span class="threat-chip" title="${t.reason}"><strong>${t.name}</strong> (${t.target_role} · ${t.probability_pct}%)</span>`
      )
      .join("");
}

function renderSideAdvisor() {
  const sa = STATE.analysis.side_advisor;
  if (!sa) return;
  const cls = sa.recommended_side === "BLUE" ? "blue" : "red";
  $("sideAdvMeta").textContent = `G${sa.target_game} · ${sa.open_s_tier_count} S-TIER OPEN · ${sa.locked_total} LOCKED`;
  $("sideAdvisorBody").innerHTML = `
    <div class="side-adv-box">
      <div class="side-adv-head">
        <span class="side-adv-pick ${cls}">Recommend ${sa.recommended_side} Side</span>
        <span class="mono-strong">${sa.confidence_pct}% CONFIDENCE</span>
      </div>
      <div style="font-size:12px;color:var(--ink-2);line-height:1.48;">${sa.rationale}</div>
    </div>
  `;
}

function renderWpSwingSvg() {
  const wrap = $("wpSwingWrap");
  const tl = STATE.analysis.wp_timeline || { points: [], biggest_swing: null };
  const pts = tl.points || [];
  const W = 280;
  const H = 30;
  const maxStep = 20;
  const sx = (step) => 5 + (step / maxStep) * (W - 10);
  const sy = (wp) => H - 4 - ((Math.max(0.30, Math.min(0.70, wp)) - 0.30) / 0.40) * (H - 8);
  const poly = pts.map((p) => `${sx(p.step).toFixed(1)},${sy(p.blue_wp).toFixed(1)}`).join(" ");
  const big = tl.biggest_swing;
  const defaultTxt = big
    ? `SWING: <strong>${big.slot} ${big.champion_name}</strong> (${big.delta_wp >= 0 ? "+" : ""}${(big.delta_wp * 100).toFixed(1)}%)`
    : `DRAFT SWING: STEP ${STATE.step_index}/20`;

  const dots = pts
    .filter((p) => p.step === 0 || p.action === "PICK" || p.step === pts.length - 1)
    .map((p) => {
      const col = p.step === 0 ? "var(--ink-3)" : p.blue_wp >= 0.5 ? "var(--blue)" : "var(--red)";
      const r = p.step === pts.length - 1 ? 3.2 : 2.3;
      const tip = `${p.slot} ${p.champion_name} · Blue ${(p.blue_wp * 100).toFixed(1)}% (${p.delta_wp >= 0 ? "+" : ""}${(p.delta_wp * 100).toFixed(1)}%)`;
      return `<circle class="wp-dot" cx="${sx(p.step).toFixed(1)}" cy="${sy(p.blue_wp).toFixed(1)}" r="${r}" fill="${col}" data-tip="${tip}"><title>${tip}</title></circle>`;
    })
    .join("");

  wrap.innerHTML = `
    <svg viewBox="0 0 ${W} ${H}" width="240" height="28" style="display:block;flex-shrink:0;" role="img" aria-label="Turn-by-turn Blue Win Probability">
      <line x1="5" y1="${(H / 2).toFixed(1)}" x2="${W - 5}" y2="${(H / 2).toFixed(1)}" stroke="var(--hairline-strong)" stroke-dasharray="2 3" stroke-width="1"/>
      ${pts.length > 1 ? `<polyline points="${poly}" fill="none" stroke="var(--ink-1)" stroke-width="1.6"/>` : ""}
      ${dots}
    </svg>
    <span class="swing-note" id="swingNote">${defaultTxt}</span>
  `;

  wrap.querySelectorAll(".wp-dot").forEach((dot) => {
    dot.addEventListener("mouseenter", () => {
      const note = $("swingNote");
      if (note) note.innerHTML = `<strong>${dot.dataset.tip}</strong>`;
    });
    dot.addEventListener("mouseleave", () => {
      const note = $("swingNote");
      if (note) note.innerHTML = defaultTxt;
    });
  });
}

function getFilteredChampions() {
  const q = $("searchInput").value.trim().toLowerCase();
  return CHAMPIONS.filter((c) => {
    if (q && !c.name.toLowerCase().includes(q) && !c.id.includes(q) && !c.code.toLowerCase().includes(q)) return false;
    if (ACTIVE_ROLE === "FLEX" && !c.is_flex) return false;
    if (ACTIVE_ROLE !== "ALL" && ACTIVE_ROLE !== "FLEX" && !c.roles.includes(ACTIVE_ROLE)) return false;
    return true;
  });
}

function renderChampionMatrix() {
  const grid = $("champGrid");
  const side = STATE.current_turn ? STATE.current_turn.side : "BLUE";
  const used = new Set([...STATE.blue_bans, ...STATE.red_bans, ...STATE.blue_picks, ...STATE.red_picks]);
  const locked = STATE.fearless_locked[side] || {};

  grid.innerHTML = "";
  const list = getFilteredChampions();
  if (!list.length) {
    grid.innerHTML = `
      <div class="empty-filter">
        <span>No champions match the current search / role filter.</span>
        <button class="btn-tiny" id="btnClearFilter">CLEAR FILTER</button>
      </div>
    `;
    $("btnClearFilter").onclick = () => {
      $("searchInput").value = "";
      ACTIVE_ROLE = "ALL";
      document.querySelectorAll("#roleFilters .fbtn").forEach((b) => b.classList.toggle("active", b.dataset.role === "ALL"));
      renderChampionMatrix();
    };
    return;
  }

  list.forEach((c) => {
    const btn = document.createElement("button");
    btn.className = "c-tile";
    const lockGame = locked[c.id];
    const isDisabled = used.has(c.id) || Boolean(lockGame) || STATE.is_game_draft_complete;
    if (lockGame) btn.classList.add("locked");
    btn.disabled = isDisabled;
    const pro = c.pro_2026 || {};
    const wrTxt = pro.picks ? `${(pro.winrate * 100).toFixed(1)}% WR` : `T${Math.round(c.tier * 100)}`;
    const pbPct = pro.presence ? `${Math.round(pro.presence * 100)}% P/B` : `T${Math.round(c.tier * 100)}`;
    if (pro.picks) {
      btn.title = `${c.name} (${c.roles.join("/")}) — 2026 Pro: ${wrTxt} · ${(pro.presence * 100).toFixed(1)}% P/B (${pro.picks}P / ${pro.bans}B)`;
    }
    btn.innerHTML = `
      <div class="c-tile-top">
        <span class="c-name">${c.name}</span>
        <span class="c-code">${c.code}</span>
      </div>
      <div class="c-bot">
        <span>${c.roles.join("/")}</span>
        ${lockGame ? `<span class="c-lock-badge">G${lockGame} LOCK</span>` : c.is_flex ? `<span class="c-flex">FLEX</span>` : `<span>${pbPct}</span>`}
      </div>
    `;
    btn.onclick = () => doAction(c.id);
    grid.appendChild(btn);
  });
}

function renderVaultAndBurnDown() {
  const pinch = $("pinchMatrix");
  pinch.innerHTML = "";
  ["BLUE", "RED"].forEach((side) => {
    const prof = side === "BLUE" ? STATE.analysis.blue_profile : STATE.analysis.red_profile;
    const col = document.createElement("div");
    col.className = "burn-side";
    let html = `<div class="block-head"><span class="micro-lbl">${side} · ${prof.name}</span><span class="mono-muted">STAGE / SCRIM</span></div>`;
    (STATE.analysis.pinch_alerts[side] || []).forEach((row) => {
      const tags = (row.pool || [])
        .map((p) => {
          const burned = p.status !== "AVAILABLE";
          const suffix = p.status.startsWith("G") ? ` (${p.status.split("_")[0]})` : "";
          return `<span class="ptag tier-${p.tier}${burned ? " burned" : ""}" title="${p.tier} comfort ${Math.round(p.score * 100)}%">${p.name}${suffix}</span>`;
        })
        .join("");
      const badgeText = row.filled ? `LOCKED: ${CHAMP_MAP[row.filled_by].code}` : `${row.severity} · ${row.remaining_stage_count}S`;
      html += `
        <div class="burn-row">
          <div class="burn-head">
            <span><strong>${row.role}</strong> <span class="mono-muted">${row.player}</span></span>
            <span class="sev-pill sev-${row.filled ? "OK" : row.severity}">${badgeText}</span>
          </div>
          <div class="pool-tags">${tags || '<span class="mono-muted">No recorded comfort data</span>'}</div>
        </div>
      `;
    });
    col.innerHTML = html;
    pinch.appendChild(col);
  });

  const blist = $("branchList");
  const branches = STATE.branches || [];
  if (!branches.length) {
    blist.innerHTML = `<div class="mono-muted">No branches saved yet. Click "Fork Branch" or press ⌘K to snapshot a What-If prep state.</div>`;
  } else {
    blist.innerHTML = "";
    branches.forEach((br) => {
      const item = document.createElement("div");
      item.className = "branch-item";
      item.innerHTML = `
        <div>
          <strong>${br.name}</strong>
          <div class="mono-muted">Game ${br.current_game} · Step ${br.step_index}/20 · ${br.locked_games} locked games</div>
        </div>
        <button class="btn-tiny">RESTORE</button>
      `;
      item.querySelector("button").onclick = async () => {
        STATE = await api("/api/branch/load", "POST", { branch_id: br.id });
        renderAll();
        showToast(`Restored branch "${br.name}".`, true);
      };
      blist.appendChild(item);
    });
  }

  const vault = $("vaultList");
  if (!STATE.completed_games.length) {
    vault.innerHTML = `<div class="mono-muted">No games locked yet. Complete Game 1 (20 turns) and record the winner to burn 10 champions into the Bo5 Fearless vault.</div>`;
  } else {
    vault.innerHTML = "";
    STATE.completed_games.forEach((g) => {
      const box = document.createElement("div");
      box.className = "vault-game";
      const chips = [...g.blue_picks, ...g.red_picks].map((cid) => `<span class="vchip">${CHAMP_MAP[cid].name}</span>`).join("");
      box.innerHTML = `<div class="block-head" style="margin-bottom:0;"><span class="micro-lbl">GAME ${g.game_number} · WINNER: ${g.winner}</span><span class="mono-muted">10 GLOBAL LOCKS</span></div><div class="vault-chips">${chips}</div>`;
      vault.appendChild(box);
    });
  }
}

function renderMacroScouting() {
  const el = $("macroTelemetry");
  const bp = STATE.analysis.blue_profile;
  const rp = STATE.analysis.red_profile;
  const metrics = [
    ["Blue Side Win Rate", bp.stats.blue_winrate, rp.stats.blue_winrate],
    ["Red Side Win Rate", bp.stats.red_winrate, rp.stats.red_winrate],
    ["Early Bo5 (G1–G2) WR", bp.stats.g12_winrate ?? bp.stats.blue_winrate, rp.stats.g12_winrate ?? rp.stats.red_winrate],
    ["Deep Fearless (G3–G5) WR", bp.stats.g35_winrate ?? bp.stats.red_winrate, rp.stats.g35_winrate ?? rp.stats.red_winrate],
    ["First Voidgrubs Priority", bp.stats.first_grubs_rate, rp.stats.first_grubs_rate],
    ["First Dragon Priority", bp.stats.first_dragon_rate, rp.stats.first_dragon_rate],
    ["Rift Herald Control", bp.stats.herald_rate, rp.stats.herald_rate],
    ["First Tower Rate", bp.stats.first_tower_rate, rp.stats.first_tower_rate],
  ];

  let html = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:14px;">
      <div style="padding:10px 12px;border-top:2px solid var(--blue);border-bottom:1px solid var(--hairline);background:var(--surface-1);">
        <div class="micro-lbl">${bp.name} (${bp.stats.games_sampled}G)</div>
        <div style="font-size:11.5px;margin-top:4px;color:var(--ink-2);">${bp.playstyle}</div>
        <div class="mono-strong" style="margin-top:5px;color:var(--blue);">GD@15: ${(bp.stats.gd15_avg ?? 0) >= 0 ? "+" : ""}${bp.stats.gd15_avg ?? 0}g · Avg ${bp.stats.avg_duration_min}m</div>
      </div>
      <div style="padding:10px 12px;border-top:2px solid var(--red);border-bottom:1px solid var(--hairline);background:var(--surface-1);">
        <div class="micro-lbl">${rp.name} (${rp.stats.games_sampled}G)</div>
        <div style="font-size:11.5px;margin-top:4px;color:var(--ink-2);">${rp.playstyle}</div>
        <div class="mono-strong" style="margin-top:5px;color:var(--red);">GD@15: ${(rp.stats.gd15_avg ?? 0) >= 0 ? "+" : ""}${rp.stats.gd15_avg ?? 0}g · Avg ${rp.stats.avg_duration_min}m</div>
      </div>
    </div>
  `;

  metrics.forEach(([label, bv, rv]) => {
    const bpct = Math.round(bv * 100);
    const rpct = Math.round(rv * 100);
    html += `
      <div class="macro-row">
        <div class="macro-lbls">
          <span class="mono-strong" style="color:var(--blue);">${bpct}%</span>
          <span class="micro-lbl">${label}</span>
          <span class="mono-strong" style="color:var(--red);">${rpct}%</span>
        </div>
        <div class="macro-bars">
          <div class="macro-track"><div style="height:100%;background:var(--blue);width:${bpct}%"></div></div>
          <div class="macro-track"><div style="height:100%;background:var(--red);width:${rpct}%"></div></div>
        </div>
      </div>
    `;
  });
  el.innerHTML = html;
}

function renderAll() {
  const bwp = STATE.analysis.blue_win_prob * 100;
  const rwp = STATE.analysis.red_win_prob * 100;
  $("blueWpText").textContent = `${bwp.toFixed(1)}%`;
  $("redWpText").textContent = `${rwp.toFixed(1)}%`;
  $("blueWpFill").style.width = `${bwp.toFixed(1)}%`;
  $("modeSelect").value = STATE.mode;
  $("blueTeamSelect").value = STATE.blue_team_id;
  $("redTeamSelect").value = STATE.red_team_id;

  const co = STATE.analysis.stage_callout || { severity: "TACTICAL", tag: "READY", headline: "" };
  $("calloutStrip").className = `callout-strip sev-${co.severity}`;
  $("calloutTag").textContent = co.tag;
  $("calloutText").textContent = co.headline;
  const boardEv = STATE.analysis.matchup_ev + ((STATE.analysis.blue_comp.comp_score || 0) - (STATE.analysis.red_comp.comp_score || 0));
  $("calloutEv").textContent = `BOARD EV ${boardEv >= 0 ? "+" : ""}${boardEv.toFixed(3)}`;

  const turn = STATE.current_turn;
  if (turn) {
    $("turnSlotLabel").textContent = `GAME ${STATE.current_game} · STEP ${String(STATE.step_index + 1).padStart(2, "0")}/20 · ${turn.slot} (${turn.side} ${turn.action})`;
    $("lockGameBar").classList.add("hidden");
  } else {
    $("turnSlotLabel").textContent = `GAME ${STATE.current_game} COMPLETE (20/20)`;
    $("lockGameNum").textContent = String(STATE.current_game);
    $("lockGameBar").classList.remove("hidden");
  }

  renderSeriesRibbon();
  renderWpSwingSvg();
  renderSideRail("BLUE");
  renderSideRail("RED");
  renderRecommendations();
  renderActiveEdges();
  renderPhase2Threats();
  renderChampionMatrix();
  renderSideAdvisor();
  renderVaultAndBurnDown();
  renderMacroScouting();
}

async function doAction(championId) {
  try {
    STATE = await api("/api/action", "POST", { champion_id: championId });
    resetStageClock();
    renderAll();
  } catch (err) {
    showToast(`Draft Error: ${err.message}`, false);
  }
}

async function promptSaveBranch() {
  const defName = `G${STATE.current_game} ${STATE.current_turn ? STATE.current_turn.slot : "END"} Scenario`;
  const name = window.prompt("Name this Fearless Tree branch:", defName);
  if (name === null) return;
  STATE = await api("/api/branch/save", "POST", { name: name || defName, note: "" });
  renderAll();
  showToast(`Saved branch "${name || defName}".`, true);
}

/* ============================================================================
   ⌘K COACH COMMAND PALETTE
   ============================================================================ */
function buildCommands(query) {
  const q = query.trim().toLowerCase();
  const base = [
    { label: "Step AI — Execute #1 Expectimax Recommendation", hint: "AI", run: () => $("btnAutoStep").click() },
    { label: "Simulate Full Game (20/20 Turns)", hint: "SIM", run: () => $("btnAutoGame").click() },
    { label: "Undo Last Turn", hint: "Ctrl+Z", run: () => $("btnUndo").click() },
    { label: "Swap Blue / Red Sides", hint: "SIDE", run: () => $("btnSwapSides").click() },
    { label: "Fork Pre-Series Fearless Branch", hint: "TREE", run: promptSaveBranch },
    { label: "Copy Shareable Bo5 Series Link (Multi-Laptop Sync)", hint: "URL", run: () => $("btnShareLink").click() },
    { label: "Open Printable Coach Binder", hint: "PDF", run: () => $("btnExport").click() },
    { label: "Toggle Archival Paper / Evening Broadsheet Dark", hint: "THEME", run: toggleThemeMode },
    { label: "Hydrate GRID Bo5 Series JSON (Jump to Game 3 · 20 Locked)", hint: "GRID", run: () => { $("csvInput").value = SAMPLE_GRID_JSON; $("btnImportGrid").click(); switchTab("vault"); } },
    { label: "Jump → 01 Stage Draft Room", hint: "TAB", run: () => switchTab("draft") },
    { label: "Jump → 02 Pool Burn-Down & Fearless Tree", hint: "TAB", run: () => switchTab("vault") },
    { label: "Jump → 03 Macro Scouting & Oracle's Elixir CSV", hint: "TAB", run: () => switchTab("scouting") },
  ];

  const used = STATE ? new Set([...STATE.blue_bans, ...STATE.red_bans, ...STATE.blue_picks, ...STATE.red_picks]) : new Set();
  const side = STATE && STATE.current_turn ? STATE.current_turn.side : "BLUE";
  const locked = STATE ? (STATE.fearless_locked[side] || {}) : {};
  const champCmds = (q.length >= 1 && STATE && !STATE.is_game_draft_complete)
    ? CHAMPIONS.filter((c) => !used.has(c.id) && !locked[c.id] && (c.name.toLowerCase().includes(q) || c.code.toLowerCase().includes(q)))
        .slice(0, 6)
        .map((c) => ({
          label: `${STATE.current_turn.action} ${c.name} (${c.roles.join("/")})`,
          hint: c.code,
          run: () => doAction(c.id),
        }))
    : [];

  return [...champCmds, ...base.filter((b) => !q || b.label.toLowerCase().includes(q))];
}

function renderCmdPalette(query = "") {
  const items = buildCommands(query);
  const list = $("cmdList");
  if (!items.length) {
    list.innerHTML = `<div style="padding:12px 10px;color:var(--ink-3);font-size:12px;">No matching command or available champion.</div>`;
    return;
  }
  list.innerHTML = "";
  items.forEach((item) => {
    const btn = document.createElement("button");
    btn.className = "cmd-item";
    btn.innerHTML = `<span>${item.label}</span><kbd>${item.hint}</kbd>`;
    btn.onclick = () => {
      closeCmdPalette();
      item.run();
    };
    list.appendChild(btn);
  });
}

function openCmdPalette() {
  $("cmdBackdrop").classList.remove("hidden");
  $("cmdBackdrop").setAttribute("aria-hidden", "false");
  $("cmdInput").value = "";
  renderCmdPalette("");
  setTimeout(() => $("cmdInput").focus(), 10);
}

function closeCmdPalette() {
  $("cmdBackdrop").classList.add("hidden");
  $("cmdBackdrop").setAttribute("aria-hidden", "true");
}

async function init() {
  const boot = await api("/api/bootstrap");
  CHAMPIONS = boot.champions;
  CHAMPIONS.forEach((c) => (CHAMP_MAP[c.id] = c));
  TEAMS = boot.teams;
  SAMPLE_OE_CSV = boot.sample_oe_csv;
  SAMPLE_SCRIM_CSV = boot.sample_csv;
  SAMPLE_GRID_JSON = boot.sample_grid_json || "";
  STATE = boot.state;
  const dm = boot.dataset_meta || {};
  if (dm.total_matches && $("datasetProvenance")) {
    $("datasetProvenance").textContent = `${dm.season || 2026} PRO CORPUS · ${Number(dm.total_matches).toLocaleString()} MATCHES · ${dm.champion_count} CHAMPS · ${dm.team_count} TEAMS`;
  }
  if (window.location.hash.startsWith("#state=")) {
    try {
      const b64 = window.location.hash.slice("#state=".length);
      const parsedSnap = JSON.parse(decodeURIComponent(escape(atob(b64))));
      STATE = await api("/api/restore_snapshot", "POST", parsedSnap);
      showToast(`Restored shared Bo5 link (Game ${STATE.current_game} · ${STATE.step_index}/20 turns locked).`, true);
    } catch (_) {
      // Ignore malformed hash cleanly
    }
  }
  $("csvInput").value = SAMPLE_OE_CSV;
  populateTeamSelects();
  renderAll();

  document.querySelectorAll(".nav-tab").forEach((tab) => {
    tab.onclick = () => switchTab(tab.dataset.tab);
  });

  document.querySelectorAll("#roleFilters .fbtn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("#roleFilters .fbtn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      ACTIVE_ROLE = btn.dataset.role;
      renderChampionMatrix();
    };
  });

  $("searchInput").oninput = renderChampionMatrix;
  $("btnClockToggle").onclick = toggleStageClock;
  $("btnTheme").onclick = toggleThemeMode;
  $("btnCmdOpen").onclick = openCmdPalette;
  $("cmdBackdrop").onclick = (e) => {
    if (e.target === $("cmdBackdrop")) closeCmdPalette();
  };
  $("cmdInput").oninput = (e) => renderCmdPalette(e.target.value);

  $("modeSelect").onchange = async (e) => {
    STATE = await api("/api/config", "POST", { mode: e.target.value });
    renderAll();
  };
  $("blueTeamSelect").onchange = async (e) => {
    STATE = await api("/api/config", "POST", { blue_team_id: e.target.value });
    renderAll();
  };
  $("redTeamSelect").onchange = async (e) => {
    STATE = await api("/api/config", "POST", { red_team_id: e.target.value });
    renderAll();
  };
  $("btnSwapSides").onclick = async () => {
    STATE = await api("/api/swap_sides", "POST", {});
    renderAll();
  };
  $("btnAutoStep").onclick = async () => {
    STATE = await api("/api/auto_step", "POST", {});
    resetStageClock();
    renderAll();
  };
  $("btnAutoGame").onclick = async () => {
    STATE = await api("/api/auto_complete", "POST", {});
    resetStageClock();
    renderAll();
  };
  $("btnUndo").onclick = async () => {
    STATE = await api("/api/undo", "POST", {});
    renderAll();
  };
  $("btnReset").onclick = async () => {
    STATE = await api("/api/reset", "POST", {});
    resetStageClock();
    renderAll();
  };
  $("btnSaveBranch").onclick = promptSaveBranch;
  $("btnQuickBranch").onclick = promptSaveBranch;
  $("btnShareLink").onclick = async () => {
    const compact = {
      mode: STATE.mode,
      blue_team_id: STATE.blue_team_id,
      red_team_id: STATE.red_team_id,
      current_game: STATE.current_game,
      blue_bans: STATE.blue_bans,
      red_bans: STATE.red_bans,
      blue_picks: STATE.blue_picks,
      red_picks: STATE.red_picks,
      completed_games: STATE.completed_games,
    };
    const encoded = btoa(unescape(encodeURIComponent(JSON.stringify(compact))));
    const url = `${window.location.origin}${window.location.pathname}#state=${encoded}`;
    window.history.replaceState(null, "", `#state=${encoded}`);
    await navigator.clipboard?.writeText(url).catch(() => {});
    showToast(`Copied shareable Game ${STATE.current_game} series link to clipboard.`, true);
  };
  $("btnLockBlue").onclick = async () => {
    STATE = await api("/api/lock_game", "POST", { winner: "BLUE" });
    resetStageClock();
    renderAll();
  };
  $("btnLockRed").onclick = async () => {
    STATE = await api("/api/lock_game", "POST", { winner: "RED" });
    resetStageClock();
    renderAll();
  };
  $("btnLoadGrid").onclick = () => {
    $("csvTeamName").value = "Cloud9";
    $("csvInput").value = SAMPLE_GRID_JSON;
    showToast("Loaded authentic 2026-05-23 LCS Bo5 (Cloud9 vs FlyQuest) GRID JSON.", true);
  };
  $("btnPullGridLive").onclick = async () => {
    const sid = ($("gridSeriesId").value || "").trim();
    const key = ($("gridApiKey").value || "").trim();
    if (!sid) {
      showToast("Enter a GRID Series ID (e.g. 2629390) before fetching.", false);
      return;
    }
    try {
      $("csvStatus").textContent = `Querying GRID GraphQL seriesState(${sid})...`;
      const res = await api("/api/grid_live", "POST", {
        series_id: sid,
        api_key: key,
        team_name: $("csvTeamName").value || "Cloud9",
        hydrate_vault: true,
      });
      TEAMS = res.teams;
      STATE = res.state;
      if (res.raw_json) $("csvInput").value = res.raw_json;
      populateTeamSelects();
      renderAll();
      $("csvStatus").textContent = `Live GRID Series "${res.grid.series_id}" hydrated -> Game ${STATE.current_game} (${res.grid.locked_champion_count} Fearless locks).`;
      showToast(`Pulled live GRID Series ${res.grid.series_id}.`, true);
    } catch (err) {
      $("csvStatus").textContent = `Live GRID Fetch Error: ${err.message}`;
      showToast(`Live GRID Error: ${err.message}`, false);
    }
  };
  $("btnImportGrid").onclick = async () => {
    try {
      const txt = $("csvInput").value.trim().startsWith("{") ? $("csvInput").value : SAMPLE_GRID_JSON;
      $("csvInput").value = txt;
      const res = await api("/api/import_grid", "POST", {
        team_name: $("csvTeamName").value || "Cloud9",
        json_text: txt,
        hydrate_vault: true,
      });
      TEAMS = res.teams;
      STATE = res.state;
      populateTeamSelects();
      renderAll();
      $("csvStatus").textContent = `Hydrated GRID Series "${res.grid.series_id}" -> Game ${STATE.current_game} (${res.grid.locked_champion_count} champions Fearless-locked) · ${res.grid.primary_profile.name} vs ${res.grid.opponent_profile.name}.`;
      showToast(`GRID Bo5 hydrated: Game ${STATE.current_game} active with ${res.grid.locked_champion_count} Fearless locks.`, true);
    } catch (err) {
      $("csvStatus").textContent = `GRID JSON Error: ${err.message}`;
      showToast(`GRID JSON Error: ${err.message}`, false);
    }
  };
  $("btnLoadOE").onclick = () => {
    $("csvTeamName").value = "Cloud9";
    $("csvInput").value = SAMPLE_OE_CSV;
  };
  $("btnLoadScrim").onclick = () => {
    $("csvTeamName").value = "C9 Scrim Block W4";
    $("csvInput").value = SAMPLE_SCRIM_CSV;
  };
  $("btnImportCsv").onclick = async () => {
    try {
      const res = await api("/api/import_csv", "POST", {
        team_name: $("csvTeamName").value,
        csv_text: $("csvInput").value,
        assign_side: $("csvSide").value,
      });
      TEAMS = res.teams;
      STATE = res.state;
      populateTeamSelects();
      renderAll();
      $("csvStatus").textContent = `Ingested ${res.profile.source_format} → "${res.profile.name}" (${res.profile.stats.games_sampled} games, GD@15 ${res.profile.stats.gd15_avg >= 0 ? "+" : ""}${res.profile.stats.gd15_avg}g) applied to ${$("csvSide").value}.`;
      showToast(`Imported ${res.profile.name} (${res.profile.stats.games_sampled} games).`, true);
    } catch (err) {
      $("csvStatus").textContent = `Error: ${err.message}`;
      showToast(`CSV Error: ${err.message}`, false);
    }
  };
  $("btnExport").onclick = async () => {
    const res = await fetch("/api/export/brief");
    $("briefContent").textContent = await res.text();
    $("briefModal").classList.remove("hidden");
  };
  $("btnCloseBrief").onclick = () => $("briefModal").classList.add("hidden");
  $("btnPrintBrief").onclick = () => window.print();
  $("btnCopyBrief").onclick = async () => {
    await navigator.clipboard.writeText($("briefContent").textContent);
    $("btnCopyBrief").textContent = "Copied";
    setTimeout(() => ($("btnCopyBrief").textContent = "Copy Markdown"), 1500);
  };

  // Stage keyboard shortcuts: ⌘K command palette, / search, 1-5 pick rec, Ctrl+Z undo
  window.addEventListener("keydown", async (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      $("cmdBackdrop").classList.contains("hidden") ? openCmdPalette() : closeCmdPalette();
      return;
    }
    if (e.key === "Escape" && !$("cmdBackdrop").classList.contains("hidden")) {
      closeCmdPalette();
      return;
    }
    const inField = ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName);
    if (e.key === "/" && !inField) {
      e.preventDefault();
      $("searchInput").focus();
      return;
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !inField) {
      e.preventDefault();
      STATE = await api("/api/undo", "POST", {});
      renderAll();
      return;
    }
    if (!inField && ["1", "2", "3", "4", "5"].includes(e.key) && STATE && !STATE.is_game_draft_complete) {
      const rec = (STATE.analysis.recommendations || [])[Number(e.key) - 1];
      if (rec) doAction(rec.champion_id);
    }
  });
}

init();
