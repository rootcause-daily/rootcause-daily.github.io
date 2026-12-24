// Root Cause: a daily IT troubleshooting puzzle. No build step, no dependencies.
// Content lives in packs/*.json; packs/index.json lists them in display order.
// Every ticket is a day: a pack's day 1 is its start_date, day N is its Nth case. Today and every
// earlier day are playable; later tickets stay hidden until their day comes.
(() => {
"use strict";

const APP = "Root Cause";
const MAX_GUESSES = 5;
const PACK_ALIASES = { aplus: "helpdesk", kubernetes: "cloud", virtualization: "linux", soc: "helpdesk" };
const $ = id => document.getElementById(id);

// ---------- storage (best effort: private windows / blocked storage must not break the game) ----------
const store = {
  get(k, d){ try{ const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){} },
  del(k){ try{ localStorage.removeItem(k); }catch(e){} },
};

// ---------- dates & schedule ----------
function hash(s){ let h = 2166136261; for(const ch of s){ h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function mulberry32(a){ return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function shuffled(n, seed){ const r = mulberry32(seed), a = [...Array(n).keys()];
  for(let i = n - 1; i > 0; i--){ const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
const startOf = pack => { const [y, m, d] = pack.start_date.split("-").map(Number); return new Date(y, m - 1, d); };
// Day numbers are per pack, in the player's local time.
function todayNo(pack = P){ const now = new Date(), t = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.max(0, Math.round((t - startOf(pack)) / 86400000)) + 1; }
function dateOf(no){ const e = startOf(P); return new Date(e.getFullYear(), e.getMonth(), e.getDate() + no - 1); }
const fmtDate = (no, opts = { weekday: "short", day: "numeric", month: "short" }) => dateOf(no).toLocaleDateString(undefined, opts);
// The schedule is the pack's case order: day N = case N. New cases are only ever appended
// (tools/merge_batch.py), so adding content never changes an existing day. After the last case
// the pack repeats in a seeded shuffled order.
function caseForDay(pack, no){
  const day = no - 1, n = pack.cases.length, cycle = Math.floor(day / n);
  return cycle === 0 ? day : shuffled(n, hash(pack.id) + cycle)[day % n];
}
const lastDay = () => todayNo();                 // nothing after today is playable

// ---------- state ----------
let packList = [], P = null, dayNo = 1, caseIdx = 0, st = null;
const packCache = {};
const fresh = () => ({ used: [], free: [], guesses: [], done: false, won: false });
const C = () => P.cases[caseIdx];
// A pack has one button set ("actions") or several ("action_sets"); each ticket uses its own "set".
const actionsNow = () => P.action_sets ? P.action_sets[C().set || P.default_set] : P.actions;
const action = id => actionsNow().find(a => a.id === id);
const clueValue = id => C().c[id] ?? action(id).default;

// A finding is text, a packet capture {pcap: [[time, src, dst, proto, len, info], ...]} (rows may start
// with an explicit frame number), or a table {table: {columns: [...], rows: [[...]]}}; either may add a note.
const PCAP_COLS = ["No.", "Time", "Source", "Destination", "Protocol", "Length", "Info"];
function pcapClass(proto, info){
  const i = String(info), p = String(proto).toUpperCase();
  if(/Retransmission|Dup ACK|ZeroWindow|Zero ?window|Out-Of-Order|Previous segment not captured|Malformed/i.test(i)) return "bad";
  if(/\[RST/.test(i)) return "rst";
  if(/\[(SYN|FIN)/.test(i)) return "syn";
  if(p.startsWith("DNS") || p === "MDNS" || p === "LLMNR") return "dns";
  if(p === "ARP") return "arp";
  if(p.startsWith("ICMP")) return "icmp";
  if(p.startsWith("TLS") || p.startsWith("SSL") || p === "QUIC") return "tls";
  if(p.startsWith("HTTP")) return "http";
  if(p === "DHCP" || p === "BOOTP" || p === "DHCPV6") return "dhcp";
  if(p === "EAPOL" || p === "EAP" || p === "RADIUS" || p === "KRB5" || p === "LDAP" || p === "SMB2" || p === "NTLMSSP") return "auth";
  return "";
}
function tableHTML(cols, rows, rowClass = () => ""){
  return `<div class="tablewrap"><table class="clue-table"><thead><tr>${cols.map(c => `<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${
    rows.map((r, i) => `<tr class="${rowClass(r, i)}">${r.map(x => `<td>${esc(x)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
}
function clueHTML(id){
  const v = clueValue(id);
  if(typeof v === "string") return `<div class="cluetext">${esc(v)}</div>`;
  let html = "";
  if(v.pcap){
    const rows = v.pcap.map((r, i) => r.length === 7 ? r : [i + 1, ...r]);
    html += tableHTML(PCAP_COLS, rows, r => "pk " + pcapClass(r[4], r[6]));
  }
  if(v.table) html += tableHTML(v.table.columns, v.table.rows);
  if(v.note) html += `<div class="cluetext note">${esc(v.note)}</div>`;
  return html;
}

const keyClues = () => C().key?.length ? C().key : Object.keys(C().c);
const seen = id => st.used.includes(id) || st.free.includes(id);
// A guess is correct if it's the root cause or one of the case's accepted alternatives
// (e.g. "Failed hard drive" for a degraded RAID). "near" answers name a symptom, not the cause.
const isCorrect = g => g === C().dx || (C().accept || []).includes(g);
const nearHint = g => (C().near || {})[g];
const wrongGuesses = () => st.guesses.filter(g => !isCorrect(g)).length;
const score = () => st.used.length + wrongGuesses();
const isToday = () => dayNo === todayNo();

// Saved games: { dayNo: state } per pack; state.cid = the ticket's permanent id, so a content change
// can never attach an old game to a different ticket.
const daysKey = id => `ticketdle:v2:${id}:days`;
const statsKey = () => `ticketdle:v2:${P.id}:stats`;
const loadDays = id => store.get(daysKey(id), {});
function save(){
  st.cid = C().id;
  const days = loadDays(P.id); days[dayNo] = st; store.set(daysKey(P.id), days);
}
const savedFor = (s, cid) => (s && s.cid === cid) ? s : null;
function statusOf(no){
  const s = savedFor(loadDays(P.id)[no], P.cases[caseForDay(P, no)].id);
  return !s ? "new" : s.won ? "won" : s.done ? "lost" : (s.guesses?.length || s.used?.length) ? "started" : "new";
}
// Older versions saved "practice" games by ticket id; fold them into the day they belong to.
function migratePractice(){
  const key = `ticketdle:v2:${P.id}:practice`, pr = store.get(key, null);
  if(!pr) return;
  const days = loadDays(P.id), byId = new Map(P.cases.map((c, i) => [c.id, i]));
  for(const [cid, s] of Object.entries(pr)){
    const i = byId.get(cid);
    if(i !== undefined && !days[i + 1]) days[i + 1] = { ...s, cid };
  }
  store.set(daysKey(P.id), days); store.del(key);
}

// Saved games follow their ticket. If a ticket has moved to another day, move its game there too.
function migrateMoved(){
  const days = loadDays(P.id), byId = new Map(P.cases.map((c, i) => [c.id, i + 1])), out = {}, moved = [];
  for(const [no, s] of Object.entries(days)){
    const to = byId.get(s?.cid);
    if(to === undefined || P.cases[caseForDay(P, +no)]?.id === s.cid) out[no] = s;
    else moved.push([to, s]);
  }
  if(!moved.length) return;
  for(const [to, s] of moved) if(!savedFor(out[to], s.cid)?.done) out[to] = s;
  store.set(daysKey(P.id), out);
}

async function fetchJSON(url){
  const r = await fetch(url, { cache: "no-cache" });
  if(!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}
async function loadPack(id){
  const meta = packList.find(p => p.id === id) || packList[0];
  if(!packCache[meta.id]) packCache[meta.id] = await fetchJSON(`packs/${meta.file}`);
  return packCache[meta.id];
}
function setUrl(params){
  try{
    const url = new URL(location.href);
    for(const k of ["pack", "case", "day"]) url.searchParams.delete(k);
    for(const [k, v] of Object.entries(params)) if(v != null) url.searchParams.set(k, v);
    history.replaceState(null, "", url);
  }catch(e){}
}

async function selectPack(id, no = null){
  P = await loadPack(id);
  store.set("ticketdle:lastPack", P.id);
  migratePractice();
  migrateMoved();
  $("disclaimer").textContent = P.disclaimer || "";
  $("helpCats").textContent = "Categories in this pack: " + Object.values(P.categories).join(" · ");
  buildDxList();
  open(no ?? todayNo());              // day numbers depend on the pack, so resolve after loading
}

function open(no){
  dayNo = Math.min(Math.max(1, no), lastDay());
  caseIdx = caseForDay(P, dayNo);
  st = Object.assign(fresh(), savedFor(loadDays(P.id)[dayNo], C().id) || {});
  migrateGuesses(st);
  setUrl({ pack: P.id, day: isToday() ? null : dayNo });
  render();
  window.scrollTo({ top: 0 });
}
// Root causes that were merged as duplicates keep their old id as an alias; saved games may hold old ids.
function migrateGuesses(s){
  const al = P.aliases || {}, guesses = [], unlocks = [];
  s.guesses.forEach((g, i) => {
    const id = al[g] || g;
    if(!P.diagnoses[id] || guesses.includes(id)) return;      // unknown or now-duplicate guess
    guesses.push(id); unlocks.push(s.unlocks?.[i]);
  });
  s.guesses = guesses; s.unlocks = unlocks;
}
// Most recent earlier day you haven't finished (null if you're all caught up).
function latestUnplayedBefore(no){
  for(let d = Math.min(no, todayNo() + 1) - 1; d >= 1; d--){ const s = statusOf(d); if(s === "new" || s === "started") return d; }
  return null;
}

// ---------- rendering ----------
function esc(s){ return String(s).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch])); }

function render(){
  const c = C(), cat = P.diagnoses[c.dx].cat;

  $("subtitle").textContent = `${P.title} · ${isToday() ? "Today" : `Day #${dayNo}`} · ${fmtDate(dayNo)}`;
  $("modeBar").hidden = isToday();
  if(!isToday()){
    const when = fmtDate(dayNo, { weekday: "long", day: "numeric", month: "long", year: "numeric" });
    $("modeText").textContent = `Day #${dayNo} · ${when}. A past day: it won't count toward your streak.`;
    $("btnPrevDay").hidden = dayNo <= 1;
    $("btnNextDay").hidden = dayNo >= lastDay();
  }

  const p1 = c.p1 ?? /URGENT|everyone|\(x\d+\)|Monitoring|nobody|none of/i.test(c.subj + " " + c.from + " " + c.body);
  $("ticket").innerHTML = `
    <div class="meta"><span class="badge ${p1 ? "p1" : ""}">${p1 ? "P1" : "P3"}</span>
      <span>From: ${esc(c.from)}</span><span>INC-${40000 + dayNo}</span></div>
    <p class="subj">${esc(c.subj)}</p><p class="body">${esc(c.body)}</p>`;

  const groups = {};
  actionsNow().forEach(a => (groups[a.group] ??= []).push(a));
  $("actions").innerHTML = Object.entries(groups).map(([g, list]) => `<div class="group"><h3>${esc(g)}</h3>${
    list.map(a => `<button data-a="${esc(a.id)}" ${seen(a.id) || st.done ? "disabled" : ""}>${seen(a.id) ? "✓ " : ""}${esc(a.label)}</button>`).join("")
  }</div>`).join("");

  const keys = st.done ? keyClues() : [];
  const order = [...st.used, ...st.free].sort((a, b) => (st.log?.indexOf(a) ?? 0) - (st.log?.indexOf(b) ?? 0));
  $("log").innerHTML = order.reverse().map(id => {
    const free = st.free.includes(id), key = keys.includes(id);
    return `<div class="entry ${key ? "key" : ""}"><b>&gt; ${esc(action(id).label)}${free ? `<em>revealed by a wrong guess</em>` : ""}${key ? "<em>★ key evidence</em>" : ""}</b>${clueHTML(id)}</div>`;
  }).join("");

  $("guesses").innerHTML = st.guesses.map((g, i) => {
    const d = P.diagnoses[g], ok = isCorrect(g), near = !ok && nearHint(g), same = d.cat === cat;
    const cls = ok ? "green" : near ? "orange" : same ? "yellow" : "grey";
    const mark = ok ? "✔" : near ? "◐" : same ? "≈" : "✘";
    const unlocked = st.unlocks?.[i];
    return `<div class="g ${cls}">${mark} ${esc(d.name)}<small>${near ? "Close: symptom, not cause" : esc(P.categories[d.cat])}</small></div>` +
      (near ? `<div class="unlock hintline"><span>Hint</span>${esc(near)}</div>` : "") +
      (unlocked ? `<div class="unlock"><span>New finding · ${esc(action(unlocked).label)}</span>${clueHTML(unlocked)}</div>` : "");
  }).join("");
  const left = MAX_GUESSES - st.guesses.length;
  $("meter").innerHTML = `<span>🔍 Clues used: <b>${st.used.length}</b></span>` + (st.done
    ? `<span>🎯 Guesses used: <b>${st.guesses.length}</b>/${MAX_GUESSES}</span>`
    : `<span>🎯 Guesses left: <b>${left}</b>/${MAX_GUESSES}</span>`);
  $("guessHint").hidden = st.done || st.guesses.length > 0;
  $("guessBox").hidden = st.done;

  renderResult();
}

function renderResult(){
  const rc = $("resultCard"), c = C();
  if(!st.done){ rc.hidden = true; return; }
  const keys = keyClues(), found = keys.filter(seen).length;
  const winning = st.guesses.find(isCorrect);
  const viaAlt = winning && winning !== c.dx;
  const prev = latestUnplayedBefore(dayNo);
  rc.hidden = false;
  rc.innerHTML = `<div class="result">
    <h2>${st.won ? "✅ Ticket resolved" : "❌ Escalated to Tier 3"}</h2>
    <div>Root cause: <b>${esc(P.diagnoses[c.dx].name)}</b> <span class="hint">(${esc(P.categories[P.diagnoses[c.dx].cat])})</span></div>
    ${viaAlt ? `<p class="hint">Your answer, <b>${esc(P.diagnoses[winning].name)}</b>, is also correct: it's the same fault described another way.</p>` : ""}
    ${!st.won && c.accept?.length ? `<p class="hint">Also accepted: ${c.accept.map(a => esc(P.diagnoses[a].name)).join(", ")}.</p>` : ""}
    <p>${esc(c.why)}</p>
    ${c.lesson ? `<p class="lesson">💡 <b>Takeaway:</b> ${esc(c.lesson)}</p>` : ""}
    <div><b>Key evidence</b> <span class="hint">(you saw ${found} of ${keys.length})</span>
      <ul class="keylist">${keys.map(k => `<li class="${seen(k) ? "" : "miss"}">${seen(k) ? "★" : "☆"} ${esc(action(k).label)}${seen(k) ? "" : " (not checked)"}</li>`).join("")}</ul></div>
    ${c.topics?.length ? `<div class="chips">${c.topics.map(t => `<span class="chip">${esc(t)}</span>`).join("")}</div>` : ""}
    ${st.won ? `<p class="hint">Score <b>${score()}</b>: ${st.used.length} clue${st.used.length === 1 ? "" : "s"} + ${wrongGuesses()} wrong guess${wrongGuesses() === 1 ? "" : "es"}. Lower is better.</p>` : ""}
    <div class="row">
      ${prev ? `<button class="primary" data-do="prev" data-day="${prev}">Play day #${prev} (${esc(fmtDate(prev))})</button>` : `<span class="hint">You're all caught up on past days.</span>`}
      <button data-do="share">Share result</button>
      <button data-do="menu">All days</button>
      ${isToday() ? `<span class="hint" id="countdown"></span>` : ""}
    </div></div>`;
  tickCountdown();
}

// ---------- events ----------
$("actions").addEventListener("click", e => {
  const b = e.target.closest("button[data-a]"); if(!b || st.done) return;
  const id = b.dataset.a; if(seen(id)) return;
  st.used.push(id); (st.log ??= []).push(id); save(); render();
  $("log").firstElementChild?.scrollIntoView({ behavior: "smooth", block: "nearest" });
});
$("resultCard").addEventListener("click", e => {
  const b = e.target.closest("button[data-do]"); if(!b) return;
  if(b.dataset.do === "share") share();
  else if(b.dataset.do === "menu") showMenu();
  else if(b.dataset.do === "prev") open(+b.dataset.day);
});
$("btnToday").onclick = () => open(todayNo());
$("btnPrevDay").onclick = () => open(dayNo - 1);
$("btnNextDay").onclick = () => open(dayNo + 1);
document.querySelectorAll("dialog").forEach(d => d.addEventListener("click", e => {
  if(e.target.closest("[data-close]") || e.target === d) d.close();
}));
$("btnHelp").onclick = () => $("dlgHelp").showModal();
$("btnStats").onclick = showStats;
$("btnMenu").onclick = showMenu;

// ---------- guessing with autocomplete ----------
// Search: words are reduced to a rough stem so "failure", "failed" and "failing" all match "fail".
// Each diagnosis is searchable by its name, its synonyms ("aka" in the pack), its category and its id.
const SUFFIXES = ["ations", "ation", "ings", "ing", "ures", "ure", "ions", "ion", "ers", "er", "ed", "es", "ly", "s"];
const stem = w => { for(const s of SUFFIXES) if(w.length - s.length >= 3 && w.endsWith(s)) return w.slice(0, -s.length); return w; };
const tokens = s => s.toLowerCase().split(/[^a-z0-9.+^%-]+/).filter(Boolean).map(stem);
const tokMatch = (q, t) => t.startsWith(q) || (q.length >= 4 && t.length >= 4 && q.startsWith(t));

let DX = [], matches = [], sel = -1, chosen = null, grouped = false;
function buildDxList(){
  DX = Object.entries(P.diagnoses).map(([id, d]) => ({ id, name: d.name, cat: d.cat,
    fields: [[tokens(d.name), 3], [tokens((d.aka || []).join(" ")), 2], [tokens(P.categories[d.cat]), 1], [tokens(id.replace(/_/g, " ")), 1]] }))
    .sort((a, b) => a.name.localeCompare(b.name));
}
function rank(d, qtoks, raw){
  let total = 0;
  for(const q of qtoks){
    let best = 0;
    for(const [toks, w] of d.fields) if(w > best && toks.some(t => tokMatch(q, t))) best = w;
    if(!best) return 0;                                   // every word must match something
    total += best;
  }
  return total + (d.name.toLowerCase().startsWith(raw) ? 5 : 0);
}
const gi = $("guessInput");
function showSugg(){
  const raw = gi.value.trim().toLowerCase(), q = tokens(raw);
  const avail = DX.filter(d => !st.guesses.includes(d.id));
  grouped = !q.length;
  if(grouped){                                            // empty box: browse everything by category
    const order = Object.keys(P.categories);
    matches = avail.slice().sort((a, b) => order.indexOf(a.cat) - order.indexOf(b.cat) || a.name.localeCompare(b.name));
  } else {
    matches = avail.map(d => [d, rank(d, q, raw)]).filter(([, s]) => s > 0)
      .sort((a, b) => b[1] - a[1] || a[0].name.localeCompare(b[0].name)).map(([d]) => d);
  }
  sel = matches.length && !grouped ? 0 : -1;
  drawSugg(raw);
}
function drawSugg(raw = ""){
  const box = $("sugg");
  if(document.activeElement !== gi || st.done){ box.hidden = true; return; }
  box.hidden = false;
  if(!matches.length){
    box.innerHTML = `<p class="empty">No root cause matches “${esc(raw)}”. Try another word, or clear the box to browse all ${DX.length} by category.</p>`;
    return;
  }
  let html = "", lastCat = null;
  matches.forEach((d, i) => {
    if(grouped && d.cat !== lastCat){ html += `<h4>${esc(P.categories[d.cat])}</h4>`; lastCat = d.cat; }
    html += `<div data-i="${i}" class="${i === sel ? "on" : ""}">${esc(d.name)}${grouped ? "" : `<small>${esc(P.categories[d.cat])}</small>`}</div>`;
  });
  box.innerHTML = html;
  box.querySelector(".on")?.scrollIntoView({ block: "nearest" });
}
function pick(i){ const d = matches[i]; if(!d) return; chosen = d.id; gi.value = d.name; $("sugg").hidden = true; }
gi.addEventListener("input", () => { chosen = null; showSugg(); });
gi.addEventListener("focus", showSugg);
gi.addEventListener("blur", () => setTimeout(() => { $("sugg").hidden = true; }, 150));
gi.addEventListener("keydown", e => {
  if(e.key === "ArrowDown" && matches.length){ e.preventDefault(); sel = (sel + 1) % matches.length; drawSugg(); }
  else if(e.key === "ArrowUp" && matches.length){ e.preventDefault(); sel = (sel - 1 + matches.length) % matches.length; drawSugg(); }
  else if(e.key === "Enter"){ e.preventDefault(); if(!$("sugg").hidden && sel >= 0) pick(sel); else submit(); }
  else if(e.key === "Escape"){ $("sugg").hidden = true; }
});
$("sugg").addEventListener("mousedown", e => { const d = e.target.closest("[data-i]"); if(d){ e.preventDefault(); pick(+d.dataset.i); } });
$("btnGuess").onclick = submit;

// Doctordle-style: a wrong guess reveals the next unseen case-specific finding for free.
// Context / red-herring clues come first and the decisive key evidence last.
function nextReveal(){
  const c = C(), keys = keyClues();
  const pool = actionsNow().map(a => a.id).filter(id => id in c.c && !seen(id));
  return pool.find(id => !keys.includes(id)) ?? keys.find(id => pool.includes(id)) ?? null;
}

function submit(){
  if(st.done) return;
  let id = chosen;
  if(!id){ const v = gi.value.trim().toLowerCase(); id = DX.find(d => d.name.toLowerCase() === v)?.id; }
  if(!id){ toast("Pick a root cause from the list"); return; }
  if(st.guesses.includes(id)){ toast("Already tried that one"); return; }
  st.guesses.push(id);
  st.unlocks ??= [];
  const target = C().dx;
  if(isCorrect(id)){ st.done = st.won = true; }
  else if(st.guesses.length >= MAX_GUESSES){ st.done = true; }
  else {
    const r = nextReveal();
    st.unlocks[st.guesses.length - 1] = r;
    if(r){ st.free.push(r); (st.log ??= []).push(r); }
    const msg = nearHint(id) ? "Close. That's a symptom, not the root cause."
              : P.diagnoses[id].cat === P.diagnoses[target].cat ? "Right area, wrong cause." : "Different category.";
    toast(msg + (r ? " New finding unlocked." : ""));
  }
  gi.value = ""; chosen = null;
  if(st.done && isToday()) recordStats();
  save(); render();
  if(st.done) $("resultCard").scrollIntoView({ behavior: "smooth", block: "start" });
  else $("guesses").lastElementChild?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ---------- stats (today's ticket only, like Wordle) ----------
const emptyStats = () => ({ played: 0, won: 0, streak: 0, best: 0, last: null, dist: {} });
function recordStats(){
  const s = store.get(statsKey(), emptyStats());
  if(s.last === dayNo) return;
  s.played++;
  if(st.won){ s.won++; s.streak = (s.last === dayNo - 1 ? s.streak : 0) + 1; s.best = Math.max(s.best, s.streak);
    const b = Math.min(score(), 10); s.dist[b] = (s.dist[b] || 0) + 1; }
  else { s.streak = 0; s.dist.X = (s.dist.X || 0) + 1; }
  s.last = dayNo; store.set(statsKey(), s);
}
function showStats(){
  const s = store.get(statsKey(), emptyStats());
  $("statsTitle").textContent = `Stats · ${P.title}`;
  $("statsGrid").innerHTML = [["Played", s.played], ["Resolved %", s.played ? Math.round(100 * s.won / s.played) : 0], ["Streak", s.streak], ["Best", s.best]]
    .map(([l, v]) => `<div><b>${v}</b><span>${l}</span></div>`).join("");
  const keys = [0,1,2,3,4,5,6,7,8,9,10,"X"], max = Math.max(1, ...keys.map(k => s.dist[k] || 0));
  const dist = $("dist"); dist.textContent = "";
  for(const k of keys){
    const row = document.createElement("div"), lbl = document.createElement("span"), bar = document.createElement("i");
    lbl.className = "lbl"; lbl.textContent = k === 10 ? "10+" : k;
    bar.textContent = s.dist[k] || 0; bar.style.width = Math.max(6, 90 * (s.dist[k] || 0) / max) + "%"; // CSSOM: CSP-safe
    row.append(lbl, bar); dist.append(row);
  }
  $("dlgStats").showModal();
}

// ---------- menu: packs and every day, grouped by month ----------
function showMenu(){
  $("menuPacks").innerHTML = packList.map(p =>
    `<button class="packbtn" data-pack="${esc(p.id)}" aria-pressed="${p.id === P.id}" title="${esc(p.blurb)}"><b>${esc(p.title)}</b><small>${Math.min(todayNo(p), p.cases)} days so far</small></button>`).join("");
  $("menuBlurb").textContent = P.blurb;
  $("daysTitle").textContent = `Days · ${P.title}`;
  const t = todayNo(), last = lastDay(), days = loadDays(P.id);
  let solved = 0, played = 0, html = "", month = "";
  const label = { new: "Not played", won: "Solved", lost: "Escalated", started: "In progress" };
  for(let no = 1; no <= last; no++){
    const status = statusOf(no), d = dateOf(no);
    if(no <= t){ if(status === "won") solved++; if(status !== "new") played++; }
    const m = d.toLocaleDateString(undefined, { month: "long", year: "numeric" });
    if(m !== month){ html += `${month ? "</div>" : ""}<h4>${esc(m)}</h4><div class="daygrid">`; month = m; }
    const kind = no === t ? "today" : "";
    const s = savedFor(days[no], P.cases[caseForDay(P, no)].id);
    const sub = no === t && status === "new" ? "Today's ticket"
              : status === "won" ? `Solved · ${s.used.length + s.guesses.length - 1}` : label[status];
    html += `<a class="day ${status} ${kind}" href="?pack=${encodeURIComponent(P.id)}&day=${no}" data-day="${no}" ${no === dayNo ? 'aria-current="true"' : ""}>
      <b>#${no}</b><span>${esc(d.toLocaleDateString(undefined, { weekday: "short", day: "numeric" }))}</span><small>${esc(sub)}</small></a>`;
  }
  $("days").innerHTML = html + "</div>";
  $("daysSummary").textContent = `Today is day #${t} (${fmtDate(t)}). You've solved ${solved} of ${t} days so far.`;
  const prev = latestUnplayedBefore(t);                       // most recent unplayed day before today
  $("btnLatestUnplayed").hidden = !prev;
  if(prev) $("btnLatestUnplayed").textContent = `Latest day I haven't played (#${prev})`;
  if(prev) $("btnLatestUnplayed").dataset.day = prev;
  $("dlgMenu").showModal();
  $("days").querySelector(`[data-day="${dayNo}"]`)?.scrollIntoView({ block: "center" });
}
$("menuPacks").addEventListener("click", e => {
  const b = e.target.closest("[data-pack]"); if(!b) return;
  $("dlgMenu").close();
  selectPack(b.dataset.pack).catch(showError);
});
$("days").addEventListener("click", e => {
  const a = e.target.closest("a[data-day]"); if(!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return; // allow new tab
  e.preventDefault();
  $("dlgMenu").close();
  open(+a.dataset.day);
});
$("btnMenuToday").onclick = () => { $("dlgMenu").close(); open(todayNo()); };
$("btnLatestUnplayed").onclick = () => { $("dlgMenu").close(); open(+$("btnLatestUnplayed").dataset.day); };

// ---------- share ----------
function share(){
  const c = C(), target = P.diagnoses[c.dx].cat;
  const squares = st.guesses.map(g => isCorrect(g) ? "🟩" : nearHint(g) ? "🟧" : P.diagnoses[g].cat === target ? "🟨" : "⬛").join("");
  const head = `${APP} · ${P.title} · Day #${dayNo}`;
  const line = st.won ? `Resolved with ${st.used.length} clue${st.used.length === 1 ? "" : "s"} · score ${score()}` : "Escalated to Tier 3 😵";
  const url = document.querySelector('meta[name="app:share-url"]')?.content?.trim();
  const text = `${head} 🎫\n${"🔍".repeat(st.used.length) || "No troubleshooting needed 😎"}\n${squares}\n${line}${url ? "\n" + url : ""}`;
  if(navigator.clipboard?.writeText) navigator.clipboard.writeText(text).then(() => toast("Copied to clipboard"), () => fallbackCopy(text));
  else fallbackCopy(text);
}
function fallbackCopy(t){
  const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select();
  let ok = false; try{ ok = document.execCommand("copy"); }catch(e){}
  ta.remove(); toast(ok ? "Copied to clipboard" : "Couldn't copy. Your browser blocked the clipboard.");
}

// ---------- misc ----------
let toastT;
function toast(m){ const t = $("toast"); t.textContent = m; t.classList.add("show"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("show"), 2200); }
function tickCountdown(){
  const el = $("countdown"); if(!el) return;
  const now = new Date(), next = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1), s = Math.floor((next - now) / 1000);
  const p = n => String(n).padStart(2, "0");
  el.textContent = `Next ticket in ${p(Math.floor(s / 3600))}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}`;
}
setInterval(tickCountdown, 1000);
function showError(err){
  console.error(err);
  $("ticket").innerHTML = `<p class="subj">Couldn't load the ticket queue</p><p class="body">${esc(err.message)}.
    If you opened index.html straight from disk, serve the folder instead (see README).</p>`;
}

// ---------- disclaimer (site/disclaimer.html, editable) → then How to play ----------
function showHelpOnce(){
  if(!store.get("ticketdle:seenHelp", false)){ $("dlgHelp").showModal(); store.set("ticketdle:seenHelp", true); }
}
async function setupDisclaimer(){
  let html = "";
  try{
    const r = await fetch("disclaimer.html", { cache: "no-cache" });
    if(r.ok) html = (await r.text()).replace(/<!--[\s\S]*?-->/g, "").trim();
  }catch(e){}
  if(!html){ showHelpOnce(); return; }                       // empty or missing file = no disclaimer
  const t = document.createElement("template");
  t.innerHTML = html;
  t.content.querySelectorAll("script,style,iframe,object,embed,form").forEach(n => n.remove());
  t.content.querySelectorAll("*").forEach(el => [...el.attributes].forEach(a => {
    if(/^on/i.test(a.name) || a.name === "style") el.removeAttribute(a.name);
  }));
  t.content.querySelectorAll("a[href]").forEach(a => { a.target = "_blank"; a.rel = "noopener"; });
  $("disclaimerBody").replaceChildren(t.content);
  $("disclaimerBody").querySelector("h1,h2,h3")?.setAttribute("id", "disclaimerTitle");
  $("btnDisclaimer").hidden = false;
  const version = String(hash(html));                         // edit the file → shown once again
  const dlg = $("dlgDisclaimer");
  $("btnAccept").onclick = () => dlg.close();
  dlg.addEventListener("close", () => { store.set("ticketdle:disclaimerSeen", version); showHelpOnce(); });
  $("btnDisclaimer").onclick = () => dlg.showModal();
  if(store.get("ticketdle:disclaimerSeen", null) !== version) dlg.showModal();
  else showHelpOnce();
}

// ---------- boot ----------
(async () => {
  try{
    packList = await fetchJSON("packs/index.json");
    const qs = new URLSearchParams(location.search);
    let want = qs.get("pack") || store.get("ticketdle:lastPack", null) || packList[0].id;
    want = PACK_ALIASES[want] || want;
    if(!packList.some(p => p.id === want)) want = packList[0].id;
    const day = parseInt(qs.get("day") || qs.get("case"), 10);   // ?case=N is the old name for day N
    await selectPack(want, day > 0 ? day : null);
    await setupDisclaimer();
  }catch(err){ showError(err); }
})();
})();
