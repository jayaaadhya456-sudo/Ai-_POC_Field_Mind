/* FieldMind AI — dispatch console (vanilla JS, no build step). */
const API = "/api/v1";

async function getJSON(path) { const r = await fetch(API + path); if (!r.ok) throw await r.json().catch(() => ({detail:r.statusText})); return r.json(); }
async function postJSON(path, body) {
  const r = await fetch(API + path, { method: "POST", headers: {"Content-Type": "application/json"},
    body: body ? JSON.stringify(body) : null });
  if (!r.ok) throw await r.json().catch(() => ({detail:r.statusText})); return r.json();
}
const el = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const pct = (x) => Math.round((x || 0) * 100) + "%";
const fmtTime = (iso) => iso ? new Date(iso).toLocaleTimeString([], {hour:"2-digit", minute:"2-digit"}) : "—";

const App = (() => {
  let state = {}, selectedWo = null, customerCtx = null, trackTimer = null;

  // ---------- bootstrap ----------
  async function init() {
    document.querySelectorAll("nav .tab").forEach(t =>
      t.onclick = () => switchView(t.dataset.view));
    connectWS();
    await refreshState();
    await loadBoard();
    await loadCustomerCtx();
    await loadTechSelect();
    await loadAnalytics();
  }

  function switchView(v) {
    document.querySelectorAll("nav .tab").forEach(t => t.classList.toggle("active", t.dataset.view === v));
    document.querySelectorAll(".view").forEach(s => s.classList.toggle("active", s.id === "view-" + v));
    if (v === "board") loadBoard();
    if (v === "analytics") loadAnalytics();
    if (v === "demo") refreshState();
  }

  // ---------- websocket ----------
  function connectWS() {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws`);
    ws.onopen = () => { el("b-ws").textContent = "● live"; el("b-ws").className = "badge live"; };
    ws.onclose = () => { el("b-ws").textContent = "○ offline"; el("b-ws").className = "badge off";
      setTimeout(connectWS, 2000); };
    ws.onmessage = (m) => {
      const evt = JSON.parse(m.data);
      logEvent(evt);
      // refresh views on meaningful changes
      if (["work_order.assigned","assignment.overridden","dispatch.reoptimized","work_order.created",
           "demo.reset","work_order.status_changed","recommendation.ready"].includes(evt.type)) {
        if (el("view-board").classList.contains("active")) loadBoard();
      }
    };
  }
  function logEvent(evt) {
    const box = el("eventlog");
    const d = document.createElement("div");
    d.className = "e";
    d.innerHTML = `<span class="muted">${fmtTime(evt.time)}</span> <span class="ch">${esc(evt.channel)}</span> `
      + `<b>${esc(evt.type)}</b> <span class="muted">${esc(JSON.stringify(evt.data).slice(0,90))}</span>`;
    box.prepend(d);
    while (box.children.length > 80) box.removeChild(box.lastChild);
  }

  // ---------- state / badges ----------
  async function refreshState() {
    state = await getJSON("/demo/state");
    el("b-vertical").textContent = state.vertical;
    el("b-agent").textContent = "agent: " + state.agent_mode;
    el("b-agent").className = "badge " + (state.agent_mode === "llm" ? "on" : "off");
    el("b-llm").textContent = state.integrations.llm ? "LLM ✓" : "LLM heuristic";
    el("b-llm").className = "badge " + (state.integrations.llm ? "on" : "off");
    el("b-maps").textContent = state.integrations.maps ? "Maps ✓" : "Maps estimate";
    el("b-maps").className = "badge " + (state.integrations.maps ? "on" : "off");
    const models = await getJSON("/models");
    el("b-solver").textContent = "solver: " + models.solver;
    const c = state.counts;
    el("state-box").innerHTML = `Techs ${c.technicians} · Customers ${c.customers} · Open ${c.open} · `
      + `Assigned ${c.assigned} · In-progress ${c.in_progress} · Completed ${c.completed}`
      + `<br/>Traffic global ×${state.traffic.global}` +
      (Object.keys(state.traffic.zones).length ? ` · zones ${JSON.stringify(state.traffic.zones)}` : "");
  }

  // ---------- dispatcher board ----------
  async function loadBoard() {
    const [queue, techs] = await Promise.all([getJSON("/dispatch/queue"), getJSON("/technicians")]);
    el("queue-count").textContent = `(${queue.count})`;
    el("queue").innerHTML = queue.items.map(renderQueueCard).join("") ||
      `<div class="muted">Queue empty. Submit a request in the Customer Portal or hit Reset demo.</div>`;
    queue.items.forEach(i => { const node = el("card-" + i.work_order_id);
      if (node) node.onclick = () => openDrawer(i.work_order_id); });
    if (selectedWo && el("card-" + selectedWo)) el("card-" + selectedWo).classList.add("selected");
    renderMap(techs.items, queue.items);
    loadSlaRisks();
  }

  function renderQueueCard(i) {
    const r = i.recommendation;
    const risk = Math.round(i.sla_risk * 100);
    const riskColor = risk >= 60 ? "var(--bad)" : risk >= 35 ? "var(--warn)" : "var(--good)";
    return `<div class="card" id="card-${i.work_order_id}">
      <div class="row between"><span class="wo-num">${esc(i.wo_number)}</span>
        <span class="pill ${i.priority}">${i.priority.replace("p","P").replace("_"," ")}</span></div>
      <div class="small" style="margin:4px 0">${esc(i.issue_category)} / ${esc(i.issue_subtype)}</div>
      <div class="muted small">${esc(i.customer?.name || "")} · ${esc(i.location?.zone || "")} ·
        SLA <span style="color:${riskColor}">${risk}% risk</span></div>
      ${r ? `<div class="rec"><div class="row between">
          <span class="small">AI: <b>${esc(r.technician_name)}</b></span>
          <span class="conf">${pct(r.confidence)}</span></div></div>`
        : `<div class="rec small" style="color:var(--bad)">No feasible technician</div>`}
    </div>`;
  }

  async function openDrawer(woId) {
    selectedWo = woId;
    document.querySelectorAll(".card").forEach(c => c.classList.remove("selected"));
    el("card-" + woId)?.classList.add("selected");
    el("drawer").innerHTML = `<div class="spin">Computing the optimal assignment…</div>`;
    let rec;
    try { rec = await getJSON(`/work-orders/${woId}/recommendation`); }
    catch (e) { el("drawer").innerHTML = `<div class="muted">${esc(e.detail||e)}</div>`; return; }
    if (!rec.recommended) { el("drawer").innerHTML = `<div class="muted">No feasible technician under the hard constraints.</div>`; return; }
    const R = rec.recommended, ob = R.objective_breakdown, terms = ob.terms || {};
    const termBars = Object.entries(terms).map(([k,v]) =>
      `<div class="row between small"><span class="muted">${k}</span><span>${v}</span></div>
       <div class="bar"><i style="width:${Math.min(100, v*250)}%"></i></div>`).join("");
    el("drawer").innerHTML = `
      <div class="card" style="cursor:default">
        <div class="row between"><b>${esc(R.technician_name)}</b><span class="conf">${pct(R.confidence)} confident</span></div>
        <p class="small" style="line-height:1.5">${esc(R.explanation)}</p>
        <div class="row" style="gap:14px; flex-wrap:wrap" class="small">
          <span class="tag">🚗 ${ob.travel_min} min</span>
          <span class="tag good">🛠 skill ${pct(ob.skill_match)}</span>
          <span class="tag">⏱ SLA slack ${Math.round(ob.sla_slack_min)} min</span>
          <span class="tag">📦 ${ob.via_depot ? "depot detour" : "parts in van"}</span>
          <span class="tag">📊 load ${pct(ob.workload_pct)}</span>
        </div>
        <h3 style="margin-top:12px">Objective breakdown</h3>${termBars}
        <div class="flex" style="margin-top:10px">
          <button class="sm" onclick="App.assign('${woId}','${R.technician_id}')">✓ Accept AI pick</button>
        </div>
      </div>
      <h3>Why not someone else?</h3>
      ${rec.alternatives.map(a => `<div class="card" style="cursor:default">
        <div class="row between"><span>#${a.rank} <b>${esc(a.name||a.technician_id)}</b></span>
          <span class="muted">score ${a.score}</span></div>
        <div class="small muted" style="margin:4px 0">${esc(a.reason_not_chosen)}</div>
        <button class="sm ghost" onclick="App.override('${woId}','${a.technician_id}')">Override → this tech</button>
      </div>`).join("") || `<div class="muted small">No close alternatives.</div>`}`;
  }

  async function assign(woId, techId) {
    await postJSON(`/work-orders/${woId}/assign`, { technician_id: techId, mode: "approved" });
    selectedWo = null; el("drawer").innerHTML = `<div class="drawer-empty">Assigned ✓ — select another job.</div>`;
    await loadBoard();
  }
  async function override(woId, techId) {
    const reason = prompt("Override reason (logged as a learning signal):", "Customer continuity request");
    if (reason === null) return;
    const res = await postJSON(`/work-orders/${woId}/override`, { technician_id: techId, reason });
    el("drawer").innerHTML = `<div class="card" style="cursor:default">Override committed ✓<br/>
      <span class="muted small">Learning signal logged. Re-optimized ${res.reoptimized?.affected ?? 0} other job(s).</span></div>`;
    selectedWo = null; await loadBoard();
  }

  async function loadSlaRisks() {
    const data = await getJSON("/dispatch/sla-risks");
    el("sla-risks").innerHTML = data.items.length ? data.items.slice(0,6).map(r =>
      `<div class="row between small" style="padding:4px 0; border-bottom:1px solid var(--line)">
        <span>${esc(r.wo_number)} <span class="pill ${r.priority}">${r.priority.replace("p","P").replace("_"," ")}</span></span>
        <span style="color:var(--bad)">${Math.round(r.sla_risk*100)}%</span></div>`).join("")
      : `<div class="muted small">No jobs at SLA risk.</div>`;
  }

  async function askAssistant() {
    const q = el("assistant-q").value.trim(); if (!q) return;
    el("assistant-a").textContent = "Thinking…";
    const res = await postJSON("/assistant/query", { query: q });
    el("assistant-a").textContent = res.answer;
  }

  // ---------- map (offline SVG projection) ----------
  function renderMap(techs, jobs) {
    const pts = [...techs.map(t => t.location), ...jobs.map(j => j.location).filter(Boolean)]
      .filter(p => p && isFinite(p.lat) && isFinite(p.lng));
    if (!pts.length) return;
    const lats = pts.map(p => p.lat), lngs = pts.map(p => p.lng);
    let minLat = Math.min(...lats), maxLat = Math.max(...lats), minLng = Math.min(...lngs), maxLng = Math.max(...lngs);
    const padLat = (maxLat-minLat)*0.1 || 0.01, padLng = (maxLng-minLng)*0.1 || 0.01;
    minLat-=padLat; maxLat+=padLat; minLng-=padLng; maxLng+=padLng;
    const X = (lng) => ((lng-minLng)/(maxLng-minLng))*100;
    const Y = (lat) => (1-(lat-minLat)/(maxLat-minLat))*100;
    const svg = el("board-map");
    let s = "";
    techs.forEach(t => { const p = t.location; if (!p) return;
      const busy = t.load_pct > 0.7;
      s += `<circle cx="${X(p.lng).toFixed(2)}" cy="${Y(p.lat).toFixed(2)}" r="1.1"
        fill="${busy ? '#ff5d6c' : '#28c98b'}" opacity="0.9"><title>${esc(t.name)} (load ${pct(t.load_pct)})</title></circle>`; });
    jobs.forEach(j => { const p = j.location; if (!p) return;
      const sel = j.work_order_id === selectedWo;
      const x = X(p.lng), y = Y(p.lat);
      s += sel
        ? `<text x="${x.toFixed(2)}" y="${(y+1).toFixed(2)}" font-size="4" fill="#ffb020" text-anchor="middle">★</text>`
        : `<rect x="${(x-1).toFixed(2)}" y="${(y-1).toFixed(2)}" width="2" height="2" transform="rotate(45 ${x.toFixed(2)} ${y.toFixed(2)})" fill="#4f8cff"><title>${esc(j.wo_number)}</title></rect>`; });
    svg.innerHTML = s;
  }

  // ---------- customer portal ----------
  async function loadCustomerCtx() {
    const cs = await getJSON("/customers?limit=1");
    customerCtx = cs.items[0];
    if (customerCtx) el("cust-name").textContent = `Signed in as ${customerCtx.name} (${customerCtx.vip_tier})`;
  }
  async function submitRequest() {
    const text = el("cust-text").value.trim(); if (!text) return;
    el("triage-result").innerHTML = `<div class="spin">AI is understanding your request…</div>`;
    let res;
    try { res = await postJSON("/requests", { raw_text: text,
        customer_id: customerCtx?.id, location_id: customerCtx?.location_id }); }
    catch (e) { el("triage-result").innerHTML = `<div class="muted">${esc(e.detail||e)}</div>`; return; }
    const t = res.ai_triage;
    el("triage-result").innerHTML = `
      <div class="card" style="cursor:default">
        <div class="row between"><b>AI understood your issue</b><span class="conf">${pct(t.confidence)}</span></div>
        <table style="margin-top:6px">
          <tr><th>Category</th><td>${esc(t.issue_category)} / ${esc(t.issue_subtype)}</td></tr>
          <tr><th>Priority</th><td><span class="pill ${t.priority}">${t.priority.replace("p","P").replace("_"," ")}</span></td></tr>
          <tr><th>Skill</th><td>${t.required_skills.map(s=>esc(s.code)+" L"+s.min_level).join(", ")}</td></tr>
          <tr><th>Likely parts</th><td>${t.predicted_parts.map(p=>esc(p.sku)).join(", ")||"—"}</td></tr>
          <tr><th>Est. duration</th><td>${t.est_duration_min} min</td></tr>
          <tr><th>SLA due</th><td>${fmtTime(t.sla_due_at)}</td></tr>
        </table>
        ${t.clarifying_question ? `<div class="small" style="margin-top:8px; color:var(--warn)">${esc(t.clarifying_question)}</div>` : ""}
      </div>`;
    startTracking(res.work_order_id);
  }

  function startTracking(woId) {
    if (trackTimer) clearInterval(trackTimer);
    const tick = async () => {
      let tr; try { tr = await getJSON(`/work-orders/${woId}/track`); } catch { return; }
      const t = tr.technician;
      el("track-area").innerHTML = `
        <div class="card" style="cursor:default">
          <div class="row between"><b>${t ? esc(t.name) : "Awaiting assignment"}</b>
            <span class="tag ${tr.status==='completed'?'good':''}">${esc(tr.status)}</span></div>
          ${t ? `<div class="small muted">★ ${t.rating} rating · FTFR ${pct(t.ftfr)}</div>
            <div class="row between small" style="margin-top:6px">
              <span>ETA <b>${fmtTime(tr.eta)}</b></span>
              <span>${tr.distance_remaining_km ?? "—"} km away</span></div>` : ""}
        </div>
        <svg class="trackmap" id="track-map" viewBox="0 0 100 100" preserveAspectRatio="none"></svg>
        <div class="flex" style="margin-top:10px">
          ${["Signal verified ⭐⭐⭐⭐⭐"].length ? "" : ""}
          <span class="small muted">Rate your visit:</span>
          <span class="stars" data-wo="${woId}">★★★★★</span>
        </div>`;
      // track mini-map
      if (t && tr.tech_location && tr.destination) {
        const ps = [tr.tech_location, tr.destination];
        const lats = ps.map(p=>p.lat), lngs = ps.map(p=>p.lng);
        let mnLat=Math.min(...lats), mxLat=Math.max(...lats), mnLng=Math.min(...lngs), mxLng=Math.max(...lngs);
        const pl=(mxLat-mnLat)*0.3||0.01, pg=(mxLng-mnLng)*0.3||0.01; mnLat-=pl;mxLat+=pl;mnLng-=pg;mxLng+=pg;
        const X=(lng)=>((lng-mnLng)/(mxLng-mnLng))*100, Y=(lat)=>(1-(lat-mnLat)/(mxLat-mnLat))*100;
        el("track-map").innerHTML =
          `<line x1="${X(tr.tech_location.lng)}" y1="${Y(tr.tech_location.lat)}" x2="${X(tr.destination.lng)}" y2="${Y(tr.destination.lat)}" stroke="#273354" stroke-dasharray="2"/>
           <circle cx="${X(tr.destination.lng)}" cy="${Y(tr.destination.lat)}" r="2.4" fill="#4f8cff"/>
           <circle cx="${X(tr.tech_location.lng)}" cy="${Y(tr.tech_location.lat)}" r="2.4" fill="#28c98b"/>`;
      }
      el(`track-map`) && document.querySelector(".stars") &&
        (document.querySelector(".stars").onclick = () => rate(woId));
    };
    tick(); trackTimer = setInterval(tick, 4000);
  }
  async function rate(woId) {
    await postJSON(`/work-orders/${woId}/feedback`, { rating: 5, comment: "Fast and professional." });
    alert("Thanks — your 5★ rating feeds the technician's performance score.");
  }

  // ---------- technician PWA ----------
  async function loadTechSelect() {
    const techs = await getJSON("/technicians");
    el("tech-select").innerHTML = techs.items
      .sort((a,b)=>a.name.localeCompare(b.name))
      .map(t => `<option value="${t.technician_id}">${esc(t.name)} — ${esc(t.zone)}</option>`).join("");
    loadTechJobs();
  }
  async function loadTechJobs() {
    const id = el("tech-select").value; if (!id) return;
    const data = await getJSON(`/technicians/me/jobs?technician_id=${id}`);
    el("tech-meta").textContent = `${data.jobs.length} job(s) today · ${data.date}`;
    el("tech-jobs").innerHTML = data.jobs.map(renderTechJob).join("") ||
      `<div class="muted">No assigned jobs. Accept a recommendation on the Dispatcher Board.</div>`;
  }
  function renderTechJob(j) {
    const next = { assigned:"accepted", accepted:"en_route", en_route:"on_site",
      on_site:"in_progress", in_progress:"completed", paused:"in_progress" }[j.status];
    return `<div class="card" style="cursor:default">
      <div class="row between"><span class="wo-num">${esc(j.wo_number)}</span>
        <span class="pill ${j.priority}">${j.priority.replace("p","P").replace("_"," ")}</span></div>
      <div class="small" style="margin:4px 0">${esc(j.issue)} · ${esc(j.customer||"")}</div>
      <div class="muted small">${esc(j.address||"")} · ${j.est_duration_min} min · status <b>${esc(j.status)}</b></div>
      <div class="small" style="margin:6px 0">Parts: ${(j.required_parts||[]).map(p =>
        `<span class="tag ${p.in_van?'good':'bad'}">${esc(p.sku)} ${p.in_van?'✓ van':'✗'}</span>`).join(" ") || "—"}</div>
      <div class="flex" style="margin-top:6px">
        ${next ? `<button class="sm" onclick="App.techStatus('${j.work_order_id}','${next}')">${next.replace("_"," ")}</button>` : ""}
        <button class="sm ghost" onclick="App.draftReport('${j.work_order_id}','${esc(j.issue)}')">📝 AI report</button>
        ${j.nav_url ? `<a href="${j.nav_url}" target="_blank"><button class="sm ghost">🧭 Navigate</button></a>` : ""}
      </div>
      <div id="report-${j.work_order_id}" class="small" style="margin-top:6px"></div>
    </div>`;
  }
  async function techStatus(woId, status) {
    try { await postJSON(`/work-orders/${woId}/status`, { status }); }
    catch (e) { alert(e.detail || e); return; }
    await loadTechJobs();
  }
  async function draftReport(woId, issue) {
    el("report-"+woId).innerHTML = `<span class="spin">AI is drafting the service report…</span>`;
    const res = await postJSON(`/work-orders/${woId}/report`, {
      ai_assist: true, notes: "Diagnosed and resolved on site; verified operation with customer.",
      parts_used: [], checklist: [{item:"Operation verified", result:"pass"}],
      signature_data_url: "data:image/png;base64,demo" });
    el("report-"+woId).innerHTML = `<div class="card" style="cursor:default">
      <b>AI-drafted report ${res.ai_drafted?"✓":""}</b><p>${esc(res.work_performed)}</p>
      <span class="muted">Reviewed & signed.</span></div>`;
  }

  // ---------- analytics ----------
  async function loadAnalytics() {
    const ba = await getJSON("/analytics/before-after").catch(e => ({note:e.detail||e}));
    if (ba.deltas) {
      const rows = [
        ["Avg travel / job (min)", ba.before.avg_travel_min, ba.after.avg_travel_min, ba.deltas.avg_travel_min, true],
        ["First-time-fix (skill+parts)", pct(ba.before.ftfr_proxy), pct(ba.after.ftfr_proxy), ba.deltas.ftfr_proxy, false],
        ["SLA compliance", pct(ba.before.sla_compliance), pct(ba.after.sla_compliance), ba.deltas.sla_compliance, false],
        ["Technician utilization", pct(ba.before.utilization), pct(ba.after.utilization), ba.deltas.utilization, false],
        ["Jobs / technician", ba.before.jobs_per_tech, ba.after.jobs_per_tech, ba.deltas.jobs_per_tech, false],
      ];
      el("ba-table").innerHTML = `<div class="muted small" style="margin-bottom:8px">Same ${ba.jobs} open jobs · solver: ${ba.solver}</div>
        <table><tr><th>Metric</th><th>Before (manual)</th><th>After (FieldMind)</th><th>Δ</th></tr>
        ${rows.map(([l,b,a,d,lower]) => {
          let delta = d.delta_pts!==undefined ? (d.delta_pts>0?"+":"")+d.delta_pts+" pts"
            : d.delta_pct!==undefined ? (d.delta_pct>0?"+":"")+d.delta_pct+"%" : "";
          const good = lower ? (parseFloat(a)<=parseFloat(b)) : true;
          return `<tr><td>${l}</td><td>${b}</td><td><b>${a}</b></td>
            <td class="delta ${good?'up':'down'}">${delta}</td></tr>`; }).join("")}
        </table>`;
    } else {
      el("ba-table").innerHTML = `<div class="muted">${esc(ba.note||"No open work to compare.")}</div>`;
    }
    const k = await getJSON("/analytics/kpis");
    el("kpi").innerHTML = [
      ["FTFR (historical)", pct(k.ftfr)], ["SLA compliance", pct(k.sla_compliance)],
      ["Avg CSAT", k.avg_csat + " / 5"], ["Utilization", pct(k.technician_utilization)],
      ["Active techs", k.active_technicians], ["Open now", k.open_now],
    ].map(([l,v]) => `<div class="box"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  }
  async function managerSummary() {
    el("mgr-summary").textContent = "Summarizing…";
    const res = await getJSON("/analytics/summary");
    el("mgr-summary").textContent = res.summary;
  }

  // ---------- demo control ----------
  async function disrupt(type) {
    el("disrupt-result").textContent = "Firing disruption…";
    const body = { type };
    if (type === "traffic_incident") body.region = "south";
    if (type === "emergency") body.raw_text = prompt("Emergency description:",
      "Hospital ICU backup power unit is failing intermittently.") || undefined;
    const res = await postJSON("/demo/disruption", body);
    el("disrupt-result").textContent = JSON.stringify(res, null, 2).slice(0, 1200);
    await refreshState(); await loadBoard();
  }
  async function reset(vertical) {
    el("disrupt-result") && (el("disrupt-result").textContent = "Resetting & reseeding…");
    await postJSON("/demo/reset" + (vertical ? `?vertical=${vertical}` : ""));
    selectedWo = null;
    await refreshState(); await loadBoard(); await loadCustomerCtx(); await loadTechSelect(); await loadAnalytics();
    if (el("disrupt-result")) el("disrupt-result").textContent = "Clean state ready.";
  }

  return { init, switchView, assign, override, askAssistant, submitRequest,
    loadTechJobs, techStatus, draftReport, loadAnalytics, managerSummary, disrupt, reset };
})();

window.App = App;
document.addEventListener("DOMContentLoaded", App.init);
