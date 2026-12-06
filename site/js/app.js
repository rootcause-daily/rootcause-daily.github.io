// Ticketdle: a daily IT troubleshooting puzzle. No build step, no dependencies.
// Content lives in packs/*.json; packs/index.json lists them in display order.
(() => {
"use strict";

const MAX_GUESSES = 5;
const EPOCH = new Date(2026, 11, 1);           // daily puzzle #1 = 1 Dec 2026 (player's local time)
const $ = id => document.getElementById(id);

// ---------- storage (best effort: private windows / blocked storage must not break the game) ----------
const store = {
  get(k, d){ try{ const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem(k, JSON.stringify(v)); }catch(e){} },
};

// ---------- dates & deterministic daily order ----------
function hash(s){ let h = 2166136261; for(const ch of s){ h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
function mulberry32(a){ return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function shuffled(n, seed){ const r = mulberry32(seed), a = [...Array(n).keys()];
  for(let i = n - 1; i > 0; i--){ const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function todayNo(){ const now = new Date(), t = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  return Math.max(0, Math.round((t - EPOCH) / 86400000)) + 1; }
function dateOf(no){ return new Date(EPOCH.getFullYear(), EPOCH.getMonth(), EPOCH.getDate() + no - 1); }
const fmtDate = (no, opts = { weekday: "short", day: "numeric", month: "short" }) => dateOf(no).toLocaleDateString(undefined, opts);
function caseForDay(pack, no){
  const day = no - 1, n = pack.cases.length, cycle = Math.floor(day / n);
  return shuffled(n, hash(pack.id) + cycle)[day % n];
}

// ---------- state ----------
// view: { kind: "daily", no }  or  { kind: "practice", idx }
let packList = [], P = null, view = null, caseIdx = 0, st = null;
const packCache = {};
const fresh = () => ({ used: [], free: [], guesses: [], done: false, won: false });
const C = () => P.cases[caseIdx];
const action = id => P.actions.find(a => a.id === id);
const clueText = id => C().c[id] ?? action(id).default;
const keyClues = () => C().key?.length ? C().key : Object.keys(C().c);
const seen = id => st.used.includes(id) || st.free.includes(id);
const wrongGuesses = () => st.guesses.filter(g => g !== C().dx).length;
const score = () => st.used.length + wrongGuesses();
const isToday = () => view.kind === "daily" && view.no === todayNo();
const daysKey = id => `ticketdle:${id}:days`;
const statsKey = () => `ticketdle:${P.id}:stats`;

function loadDays(id){
  const days = store.get(daysKey(id), {});
  const legacy = store.get(`ticketdle:${id}:daily`, null);          // pre-archive format: today only
  if(legacy && !days[legacy.no]){ days[legacy.no] = legacy.st; store.set(daysKey(id), days); }
  return days;
}
function save(){
  if(view.kind !== "daily") return;
  const days = loadDays(P.id); days[view.no] = st; store.set(daysKey(P.id), days);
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

async function selectPack(id, next = { kind: "daily", no: todayNo() }){
  P = await loadPack(id);
  store.set("ticketdle:lastPack", P.id);
  $("disclaimer").textContent = P.disclaimer || "";
  $("helpCats").textContent = "Categories in this pack: " + Object.values(P.categories).join(" · ");
  buildDxList();
  open(next);
}

function open(next){
  view = next;
  if(view.kind === "daily"){
    view.no = Math.min(Math.max(1, view.no), todayNo());
    caseIdx = caseForDay(P, view.no);
    st = Object.assign(fresh(), loadDays(P.id)[view.no] || {});
    setUrl({ pack: P.id, day: isToday() ? null : view.no });
  } else {
    caseIdx = view.idx ?? Math.floor(Math.random() * P.cases.length);
    view.idx = caseIdx;
    st = fresh();
    setUrl({ pack: P.id, case: caseIdx + 1 });
  }
  render();
  window.scrollTo({ top: 0 });
}

// ---------- rendering ----------
function esc(s){ return String(s).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch])); }

function render(){
  const c = C(), cat = P.diagnoses[c.dx].cat;

  // header + mode bar
  if(view.kind === "daily"){
    $("subtitle").textContent = `${P.title} · #${view.no} · ${fmtDate(view.no)}`;
  } else {
    $("subtitle").textContent = `${P.title} · Practice`;
  }
  const bar = $("modeBar");
  bar.hidden = isToday();
  if(!isToday()){
    $("modeText").textContent = view.kind === "daily"
      ? `Past ticket #${view.no} from ${fmtDate(view.no, { weekday: "long", day: "numeric", month: "long" })}. Doesn't count toward your streak.`
      : `Practice ticket ${caseIdx + 1} of ${P.cases.length}. Doesn't count toward stats.`;
  }

  // ticket
  const p1 = c.p1 ?? /URGENT|everyone|\(x\d+\)|Monitoring|nobody|none of/i.test(c.subj + " " + c.from + " " + c.body);
  const ref = view.kind === "daily" ? `INC-${40000 + view.no}` : `PRACTICE-${caseIdx + 1}`;
  $("ticket").innerHTML = `
    <div class="meta"><span class="badge ${p1 ? "p1" : ""}">${p1 ? "P1" : "P3"}</span>
      <span>From: ${esc(c.from)}</span><span>${ref}</span></div>
    <p class="subj">${esc(c.subj)}</p><p class="body">${esc(c.body)}</p>`;

  // troubleshooting buttons
  const groups = {};
  P.actions.forEach(a => (groups[a.group] ??= []).push(a));
  $("actions").innerHTML = Object.entries(groups).map(([g, list]) => `<div class="group"><h3>${esc(g)}</h3>${
    list.map(a => `<button data-a="${esc(a.id)}" ${seen(a.id) || st.done ? "disabled" : ""}>${seen(a.id) ? "✓ " : ""}${esc(a.label)}</button>`).join("")
  }</div>`).join("");

  // findings log (newest first)
  const keys = st.done ? keyClues() : [];
  const order = [...st.used, ...st.free].sort((a, b) => (st.log?.indexOf(a) ?? 0) - (st.log?.indexOf(b) ?? 0));
  $("log").innerHTML = order.reverse().map(id => {
    const free = st.free.includes(id), key = keys.includes(id);
    return `<div class="entry ${key ? "key" : ""}"><b>&gt; ${esc(action(id).label)}${free ? `<em>revealed by a wrong guess</em>` : ""}${key ? "<em>★ key evidence</em>" : ""}</b>${esc(clueText(id))}</div>`;
  }).join("");

  // guesses, each wrong one followed by the finding it unlocked
  $("guesses").innerHTML = st.guesses.map((g, i) => {
    const d = P.diagnoses[g], ok = g === c.dx, same = d.cat === cat;
    const unlocked = st.unlocks?.[i];
    return `<div class="g ${ok ? "green" : same ? "yellow" : "grey"}">${ok ? "✔" : same ? "≈" : "✘"} ${esc(d.name)}<small>${esc(P.categories[d.cat])}</small></div>` +
      (unlocked ? `<div class="unlock"><span>New finding · ${esc(action(unlocked).label)}</span>${esc(clueText(unlocked))}</div>` : "");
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
  rc.hidden = false;
  rc.innerHTML = `<div class="result">
    <h2>${st.won ? "✅ Ticket resolved" : "❌ Escalated to Tier 3"}</h2>
    <div>Root cause: <b>${esc(P.diagnoses[c.dx].name)}</b> <span class="hint">(${esc(P.categories[P.diagnoses[c.dx].cat])})</span></div>
    <p>${esc(c.why)}</p>
    ${c.lesson ? `<p class="lesson">💡 <b>Takeaway:</b> ${esc(c.lesson)}</p>` : ""}
    <div><b>Key evidence</b> <span class="hint">(you saw ${found} of ${keys.length})</span>
      <ul class="keylist">${keys.map(k => `<li class="${seen(k) ? "" : "miss"}">${seen(k) ? "★" : "☆"} ${esc(action(k).label)}${seen(k) ? "" : " (not checked)"}</li>`).join("")}</ul></div>
    ${c.topics?.length ? `<div class="chips">${c.topics.map(t => `<span class="chip">${esc(t)}</span>`).join("")}</div>` : ""}
    ${st.won ? `<p class="hint">Score <b>${score()}</b>: ${st.used.length} clue${st.used.length === 1 ? "" : "s"} + ${wrongGuesses()} wrong guess${wrongGuesses() === 1 ? "" : "es"}. Lower is better.</p>` : ""}
    <div class="row">
      <button class="primary" data-do="share">Share result</button>
      <button data-do="menu">More tickets</button>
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
  if(b.dataset.do === "share") share(); else showMenu();
});
$("btnToday").onclick = () => open({ kind: "daily", no: todayNo() });
document.querySelectorAll("dialog").forEach(d => d.addEventListener("click", e => {
  if(e.target.closest("[data-close]") || e.target === d) d.close();
}));
$("btnHelp").onclick = () => $("dlgHelp").showModal();
$("btnStats").onclick = showStats;
$("btnMenu").onclick = showMenu;

// ---------- guessing with autocomplete ----------
let DX = [], matches = [], sel = -1, chosen = null;
function buildDxList(){
  DX = Object.entries(P.diagnoses).map(([id, d]) => ({ id, name: d.name, cat: d.cat,
    key: (d.name + " " + P.categories[d.cat] + " " + id.replace(/_/g, " ")).toLowerCase() }))
    .sort((a, b) => a.name.localeCompare(b.name));
}
function showSugg(){
  const words = $("guessInput").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  matches = DX.filter(d => !st.guesses.includes(d.id) && words.every(w => d.key.includes(w)));
  sel = matches.length ? 0 : -1; drawSugg();
}
function drawSugg(){
  const box = $("sugg");
  if(!matches.length || document.activeElement !== $("guessInput")){ box.hidden = true; return; }
  box.hidden = false;
  box.innerHTML = matches.map((d, i) => `<div data-i="${i}" class="${i === sel ? "on" : ""}">${esc(d.name)}<small>${esc(P.categories[d.cat])}</small></div>`).join("");
  box.querySelector(".on")?.scrollIntoView({ block: "nearest" });
}
function pick(i){ const d = matches[i]; if(!d) return; chosen = d.id; $("guessInput").value = d.name; $("sugg").hidden = true; }
const gi = $("guessInput");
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
// Context / red-herring clues come first and the decisive key evidence last, so early misses help a bit
// and later misses help a lot.
function nextReveal(){
  const c = C(), keys = keyClues();
  const pool = P.actions.map(a => a.id).filter(id => id in c.c && !seen(id));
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
  if(id === target){ st.done = st.won = true; }
  else if(st.guesses.length >= MAX_GUESSES){ st.done = true; }
  else {
    const r = nextReveal();
    st.unlocks[st.guesses.length - 1] = r;
    if(r){ st.free.push(r); (st.log ??= []).push(r); }
    const near = P.diagnoses[id].cat === P.diagnoses[target].cat;
    toast((near ? "Right area, wrong cause." : "Different category.") + (r ? " New finding unlocked." : ""));
  }
  gi.value = ""; chosen = null;
  if(st.done && isToday()) recordStats();
  save(); render();
  if(st.done) $("resultCard").scrollIntoView({ behavior: "smooth", block: "start" });
  else $("guesses").lastElementChild?.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ---------- stats (today's daily only, like Wordle) ----------
const emptyStats = () => ({ played: 0, won: 0, streak: 0, best: 0, last: null, dist: {} });
function recordStats(){
  const s = store.get(statsKey(), emptyStats());
  if(s.last === view.no) return;
  s.played++;
  if(st.won){ s.won++; s.streak = (s.last === view.no - 1 ? s.streak : 0) + 1; s.best = Math.max(s.best, s.streak);
    const b = Math.min(score(), 10); s.dist[b] = (s.dist[b] || 0) + 1; }
  else { s.streak = 0; s.dist.X = (s.dist.X || 0) + 1; }
  s.last = view.no; store.set(statsKey(), s);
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

// ---------- menu: packs, past dailies, practice ----------
function showMenu(){
  $("menuPacks").innerHTML = packList.map(p =>
    `<button class="packbtn" data-pack="${esc(p.id)}" aria-pressed="${p.id === P.id}"><b>${esc(p.title)}</b><span>${esc(p.blurb)}</span><small>${p.cases} tickets</small></button>`).join("");
  $("archiveTitle").textContent = `Daily tickets · ${P.title}`;
  const days = loadDays(P.id), t = todayNo();
  let html = "";
  for(let no = t; no >= 1; no--){
    const s = days[no], status = !s ? "new" : s.won ? "won" : s.done ? "lost" : (s.guesses?.length || s.used?.length) ? "started" : "new";
    const label = { new: "Not played", won: `Solved · score ${(s?.used?.length || 0) + (s?.guesses?.length || 1) - 1}`, lost: "Escalated", started: "In progress" }[status];
    const current = view.kind === "daily" && view.no === no;
    html += `<button class="day ${status}" data-day="${no}" ${current ? 'aria-current="true"' : ""}>
      <b>#${no}</b><span>${no === t ? "Today" : esc(fmtDate(no))}</span><small>${label}</small></button>`;
  }
  $("archive").innerHTML = html;
  $("dlgMenu").showModal();
}
$("menuPacks").addEventListener("click", e => {
  const b = e.target.closest("[data-pack]"); if(!b) return;
  $("dlgMenu").close();
  selectPack(b.dataset.pack).catch(showError);
});
$("archive").addEventListener("click", e => {
  const b = e.target.closest("[data-day]"); if(!b) return;
  $("dlgMenu").close();
  open({ kind: "daily", no: +b.dataset.day });
});
$("btnRandom").onclick = () => { $("dlgMenu").close(); open({ kind: "practice" }); };
$("btnBrowse").onclick = () => { $("dlgMenu").close(); showBrowse(); };

function showBrowse(){
  $("browseTitle").textContent = `${P.title}: all ${P.cases.length} tickets`;
  $("browseList").innerHTML = P.cases.map((c, i) =>
    `<li><a href="?pack=${encodeURIComponent(P.id)}&case=${i + 1}">${esc(c.subj)}</a>${c.topics?.length ? ` <span class="hint">· ${esc(c.topics.join(", "))}</span>` : ""}</li>`).join("");
  $("dlgBrowse").showModal();
}
$("browseList").addEventListener("click", e => {
  const a = e.target.closest("a"); if(!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button !== 0) return; // allow open-in-new-tab
  e.preventDefault();
  $("dlgBrowse").close();
  open({ kind: "practice", idx: [...$("browseList").children].indexOf(a.closest("li")) });
});

// ---------- share ----------
function share(){
  const c = C(), target = P.diagnoses[c.dx].cat;
  const squares = st.guesses.map(g => g === c.dx ? "🟩" : P.diagnoses[g].cat === target ? "🟨" : "⬛").join("");
  const head = view.kind === "daily" ? `Ticketdle ${P.title} #${view.no}` : `Ticketdle ${P.title} (practice)`;
  const line = st.won ? `Resolved with ${st.used.length} clue${st.used.length === 1 ? "" : "s"} · score ${score()}` : "Escalated to Tier 3 😵";
  const url = document.querySelector('meta[name="ticketdle:share-url"]')?.content?.trim();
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

// ---------- boot ----------
(async () => {
  try{
    packList = await fetchJSON("packs/index.json");
    const qs = new URLSearchParams(location.search);
    let want = qs.get("pack") || store.get("ticketdle:lastPack", null) || packList[0].id;
    if(!packList.some(p => p.id === want)) want = packList[0].id;
    const caseNo = parseInt(qs.get("case"), 10), dayNo = parseInt(qs.get("day"), 10);
    const next = caseNo > 0 ? { kind: "practice", idx: caseNo - 1 }
               : dayNo > 0 ? { kind: "daily", no: dayNo }
               : { kind: "daily", no: todayNo() };
    await selectPack(want, next);
    if(next.kind === "practice" && !P.cases[next.idx]) open({ kind: "daily", no: todayNo() });
    if(!store.get("ticketdle:seenHelp", false)){ $("dlgHelp").showModal(); store.set("ticketdle:seenHelp", true); }
  }catch(err){ showError(err); }
})();
})();
