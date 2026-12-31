// Training-video scenario. Bot texts and button names are copied from server/bot.py, server/alerts.py
// and app/notifier.py: if those change, update them here too (see README.md).
const $ = (id) => document.getElementById(id);
const SPEED = Number(new URLSearchParams(location.search).get("speed") || 1);   // >1 = faster (for testing)
const sleep = (ms) => new Promise((r) => setTimeout(r, ms / SPEED));
const ZOOM = 2;   // #app is scaled 2x so the 540x960 layout fills the 1080x1920 video
const MENU = [["📷 Kameralar", "➕ Kamera qo'shish"], ["📊 Holat", "🎬 Sinov videosi"]];
const STORE = "Baraka market", CODE = "K7M2QX", UNTIL = "22.12.2026";

function show(id) { document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === id)); }
function chapter(n, title) { $("chapn").textContent = n; $("chapt").textContent = title; }
async function cap(text, ms) {
  $("cap").style.opacity = 0; await sleep(220);
  $("cap").innerHTML = "<div>" + text + "</div>"; $("cap").style.opacity = 1;
  await sleep(ms ?? Math.max(3800, text.replace(/<[^>]+>/g, "").length * 62));
}

// ---------------------------------------------------------------- chat
function chat(title, sub, keepMsgs) {
  show("chat"); $("ctitle").textContent = title; $("csub").textContent = sub;
  if (!keepMsgs) { $("msgs").innerHTML = ""; keyboard(null); }
}
function scrollDown() { $("msgs").scrollTo({ top: $("msgs").scrollHeight, behavior: "smooth" }); }
function esc(s) { return s.replace(/&/g, "&amp;").replace(/</g, "&lt;"); }
async function msg(who, text, o = {}) {
  if (who === "bot") await sleep(o.delay ?? 700);
  const m = document.createElement("div");
  m.className = "m " + who + (o.photo || o.video ? " media" : "");
  if (o.photo) { const i = new Image(); i.src = o.photo; m.appendChild(i); await new Promise((r) => { i.onload = r; i.onerror = r; }); }
  if (o.video) { const v = document.createElement("video"); v.src = o.video; v.muted = true; v.playsInline = true; m.appendChild(v); m.vid = v; }
  const t = document.createElement("div"); t.className = "t"; t.innerHTML = o.html ? text : esc(text); m.appendChild(t);
  $("msgs").appendChild(m);
  if (o.kb) {
    const k = document.createElement("div"); k.className = "ikb";
    o.kb.forEach((row) => { const r = document.createElement("div"); r.className = "r";
      row.forEach((l) => { const b = document.createElement("button"); b.textContent = l; r.appendChild(b); }); k.appendChild(r); });
    $("msgs").appendChild(k); m.kb = k;
  }
  scrollDown(); await sleep(350);
  return m;
}
function keyboard(rows) {
  const k = $("kbd"); k.innerHTML = ""; k.classList.toggle("on", !!rows);
  (rows || []).forEach((row) => { const r = document.createElement("div"); r.className = "r";
    row.forEach((l) => { const b = document.createElement("button"); b.textContent = l; r.appendChild(b); }); k.appendChild(r); });
}
async function type(text, shown) {
  const out = shown ?? text;
  for (let i = 1; i <= out.length; i++) { $("inp").textContent = out.slice(0, i); await sleep(out.length > 20 ? 45 : 75); }
  await sleep(300); $("inp").textContent = "";
  return msg("me", out);
}
function button(label, root = document) {
  const all = [...root.querySelectorAll("button")].filter((b) => b.textContent.trim() === label);
  if (!all.length) throw new Error("tugma yo'q: " + label);
  return all[all.length - 1];
}
async function tap(el, frame) {
  el.scrollIntoView({ block: "nearest", behavior: "smooth" }); await sleep(450);
  const r = el.getBoundingClientRect(), f = frame ? frame.getBoundingClientRect() : { left: 0, top: 0 };
  const z = frame ? ZOOM : 1;   // rects inside the iframe are in its own (unscaled) pixels
  const t = $("tap");
  t.style.left = f.left + (r.left + r.width / 2) * z + "px"; t.style.top = f.top + (r.top + r.height / 2) * z + "px";
  await sleep(480);
  t.classList.remove("on"); void t.offsetWidth; t.classList.add("on");
  el.classList.add("pressed"); await sleep(260); el.classList.remove("pressed"); await sleep(250);
}
async function tapPoint(x, y) {   // page coordinates
  const t = $("tap"); t.style.left = x + "px"; t.style.top = y + "px"; await sleep(480);
  t.classList.remove("on"); void t.offsetWidth; t.classList.add("on"); await sleep(300);
}

// ---------------------------------------------------------------- cards / browser
async function card(title, sub, items, ms, small) {
  show("card"); $("cap").innerHTML = ""; const c = $("card"); c.className = "view on" + (small ? " small" : "");
  c.innerHTML = `<h1>${title}</h1>` + (sub ? `<h2>${sub}</h2>` : "") +
    "<ul>" + items.map((x, i) => `<li style="animation-delay:${0.3 + i * (small ? 0.25 : 0.6)}s">${x}</li>`).join("") + "</ul>";
  await sleep(ms);
}
function browser(url, html) { show("browser"); $("urltext").textContent = url; $("page").innerHTML = html; }
async function fill(id, text) { const el = $(id); for (let i = 1; i <= text.length; i++) { el.textContent = text.slice(0, i); await sleep(90); } await sleep(250); }

// ---------------------------------------------------------------- voice-over
// say(spoken, caption): shows the caption and waits as long as the spoken MP3 lasts. record.js injects
// window.__voice (from voice.py's manifest) and later mixes the MP3s in at the times logged in __vlog.
window.__vlog = [];
let T0 = 0;
async function setCap(html) {
  $("cap").style.opacity = 0; await sleep(200);
  $("cap").innerHTML = html ? "<div>" + html + "</div>" : ""; $("cap").style.opacity = 1;
}
async function say(text, capHtml, pad = 350) {
  if (capHtml !== undefined) await setCap(capHtml);
  const v = (window.__voice || {})[text];
  if (!v && window.__voice) throw new Error("ovoz yo'q: " + text.slice(0, 60));
  window.__vlog.push({ text, t: performance.now() - T0 });
  await sleep((v ? v.ms : Math.max(2500, text.length * 65)) + pad);
}
// a card whose bullets appear one by one, each with its own spoken line: items = [[html, spoken], ...]
async function vcard(title, sub, items, small) {
  show("card"); await setCap(""); const c = $("card"); c.className = "view on" + (small ? " small" : "");
  c.innerHTML = `<h1>${title}</h1>` + (sub ? `<h2>${sub}</h2>` : "") + "<ul></ul>";
  for (const [html, spoken] of items) {
    if (html) { const li = document.createElement("li"); li.innerHTML = html; c.querySelector("ul").appendChild(li); }
    if (spoken) await say(spoken);
  }
}

// ---------------------------------------------------------------- board: diagrams and problem sheets
function board(html) { show("board"); $("boardin").innerHTML = html; }
// vertical chain: [{i: emoji, t: title, s: subtitle}], bad = index of a broken link (after that box)
function flowHtml(items, bad) {
  return '<div class="flow">' + items.map((x, k) => `<div class="fbox" id="fb${k}"><span class="fi">${x.i}</span><div><b>${x.t}</b>` +
    (x.s ? `<small>${x.s}</small>` : "") + "</div></div>" +
    (k < items.length - 1 ? `<div class="farr${k === bad ? " cut" : ""}">${k === bad ? "✖" : "↓"}</div>` : "")).join("") + "</div>";
}
function lit(id) { document.querySelectorAll(".lit").forEach((e) => e.classList.remove("lit")); const e = $(id); if (e) { e.classList.add("lit"); e.scrollIntoView({ block: "nearest", behavior: "smooth" }); } }
const KIND = { sign: "🔎 Belgisi", why: "❓ Sababi", fix: "✅", stop: "⛔ Bo'lmasa", warn: "⚠️ Diqqat", tip: "💡" };
// problem sheet: title + optional picture; rows appear with reveal()
function sheet(title, picture) {
  board(`<div class="sh"><h2>${title}</h2>${picture ? `<div class="pic">${picture}</div>` : ""}<div class="rows" id="rows"></div></div>`);
}
async function row(kind, html, spoken, capHtml) {
  const d = document.createElement("div"); d.className = "rw " + kind;
  d.innerHTML = `<span class="k">${KIND[kind] || kind}</span><span>${html}</span>`;
  $("rows").appendChild(d); d.classList.add("lit");
  document.querySelectorAll(".rw.lit").forEach((e) => e !== d && e.classList.remove("lit"));
  d.scrollIntoView({ block: "nearest", behavior: "smooth" });
  if (spoken) await say(spoken, capHtml);
}
// a registrator's on-screen menu (generic look, no brand)
function nvr(title, body) {
  return `<div class="nvr"><div class="nvrt">${title}</div><div class="nvrb">${body}</div><div class="nvrs">namuna — har markada ko'rinishi boshqacha</div></div>`;
}

window.__start = () => { T0 = performance.now(); return run().then(() => (window.__done = true)).catch((e) => { window.__error = String(e.stack || e); }); };
