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

// ---------------------------------------------------------------- scenario
async function run() {
  chapter("▶", "Camera AI");
  $("cap").innerHTML = "Ovozsiz video: har bir qadamda shu sariq joyda izoh chiqadi.";
  await card("Camera AI", "Do'konni ulash — agentlar uchun o'quv videosi",
    ["Do'konga kelgandan hammasi ishlaguncha, qadamma-qadam", "Hamma rasm va do'kon — chizilgan namuna"], 6000);
  await card("Camera AI nima qiladi?", "",
    ["📹 Do'kondagi kameralar (registrator) internet orqali serverga ulanadi",
     "🤖 AI javondan narsa olib, kassadan o'tmay chiqqan odamni topadi",
     "📲 Egasiga Telegram'da rasm va video keladi",
     "🔌 Do'konga hech qanday qurilma o'rnatilmaydi"], 10500);

  // 1 ---------------------------------------------------------------
  chapter(1, "Kodni oling");
  chat("Camera AI", "admin — sotuvchi (siz emas)");
  await cap("Do'konga borishdan <b>oldin</b> sotuvchiga (admin) do'kon nomini ayting. U botga shunday yozadi:", 4500);
  await type(`/yangi ${STORE} | 14`);
  const created = await msg("bot", `✅ Do'kon #12 «${STORE}» yaratildi.\nSinov muddati: 14 kun, ${UNTIL} gacha.\n\n` +
    `Do'kon egasiga yuboring:\n1) Botni oching\n2) Kodni yuboring: <b class="hl">${CODE}</b>`, { html: true });
  await cap(`Bot <b>6 belgili kod</b> beradi. «| 14» — 14 kunlik bepul sinov. Sotuvchi kodni sizga yuboradi.`);

  // 2 ---------------------------------------------------------------
  chapter(2, "Egasi botga ulanadi");
  chat("Camera AI", "bot · do'kon egasining telefoni");
  await cap("Do'konda <b>egasining telefonida</b> botni oching va «Start» ni bosing.", 3800);
  await msg("me", "/start");
  await msg("bot", "👋 Camera AI — do'koningizdagi o'g'irlikni aniqlovchi xizmat.\n\nSotuvchidan olgan 6 belgili kodni yuboring.\nSizning chat ID: 123456789");
  await cap("Sotuvchi bergan kodni yuboring:", 2600);
  await type(CODE);
  await msg("bot", `✅ «${STORE}» do'koniga ulandingiz.\nObuna: ${UNTIL} gacha.\n\nEndi «➕ Kamera qo'shish» tugmasini bosing.`);
  keyboard(MENU);
  await cap("Pastda menyu tugmalari paydo bo'ldi. Endi kameralarni ulaymiz.", 4000);

  // 3 ---------------------------------------------------------------
  chapter(3, "Kamera qo'shish");
  await cap("«➕ Kamera qo'shish» ni bosing.", 2000);
  await tap(button("➕ Kamera qo'shish", $("kbd")));
  await msg("me", "➕ Kamera qo'shish");
  await msg("bot", "Kamera yoki registrator markasini tanlang:",
    { kb: [["🔍 Avtomatik — har qanday marka (tavsiya)"], ["Hikvision", "Dahua"], ["RTSP manzil (boshqa)"], ["EZVIZ / Hik-Connect bulut"]] });
  await cap("Doim <b>«🔍 Avtomatik»</b> ni tanlang — u registrator markasini va kameralar sonini o'zi aniqlaydi.", 5000);
  await tap(button("🔍 Avtomatik — har qanday marka (tavsiya)"));
  await msg("bot", "Registrator (yoki kamera) manzili: tashqi IP yoki DDNS (masalan 85.12.34.56 yoki myshop.ddns.net):");
  await cap("<b>Manzil</b> — do'konning tashqi (oq) IP manzili yoki DDNS nomi. Uni qanday bilish — <b>7-bobda</b>.", 5200);
  await type("85.12.34.56");
  await msg("bot", "RTSP port (odatda 554; bilmasangiz 554 yozing):");
  await cap("<b>Port</b> — odatda 554. Routerda port ochgan bo'lsangiz, o'sha port (masalan 8554).", 4600);
  await type("554");
  await msg("bot", "Registrator logini (odatda admin):");
  await type("admin");
  await msg("bot", "Registrator paroli:");
  await cap("Login va parol — <b>registratorniki</b> (egasidan so'rang). Videoda parol yashirilgan.", 4300);
  await type("••••••••");
  await msg("bot", "🔍 Registrator qidirilmoqda: markasi va kameralar soni aniqlanadi (1–2 daqiqa)...");
  await sleep(2200);

  // 4 ---------------------------------------------------------------
  chapter(4, "Kameralarni tanlang");
  await msg("bot", "✅ Topildi: ONVIF, 3 ta kamera. Kerakli kameralarni tanlang (odam o'tadigan joylar: javon, kassa, eshik):",
    { kb: [["➕ Hammasini qo'shish (3)"]], delay: 300 });
  await msg("bot", "Kamera 1", { photo: "media/cam1.jpg", kb: [["✅ Kamera 1 ni qo'shish"]], delay: 400 });
  await msg("bot", "Kamera 2", { photo: "media/cam2.jpg", kb: [["✅ Kamera 2 ni qo'shish"]], delay: 400 });
  await msg("bot", "Kamera 3", { photo: "media/cam3.jpg", kb: [["✅ Kamera 3 ni qo'shish"]], delay: 400 });
  await cap("Bot registratordagi <b>hamma</b> kameralarni rasmi bilan yuboradi.", 3600);
  await cap("<b>Ombor</b> va <b>ko'cha</b> kameralarini qo'shmang (3-kamera — ombor). Faqat odam o'tadigan joylar: javon, kassa, eshik.", 5800);
  await cap("Bu do'konda 1-kamera hamma joyni ko'radi (javon, kassa, eshik), 2-kamera esa shu javonlarning o'zi. Shuning uchun faqat <b>1-kamerani</b> qo'shamiz.", 6800);
  await tap(button("✅ Kamera 1 ni qo'shish"));
  await msg("bot", "✅ «Kamera 1» qo'shildi.\n\nEndi zonalarni chizing: JAVON, KASSA, CHIQISH (eshik) va kassir o'tiradigan joy (XODIM). Zonalar chizilgach tahlil avtomatik boshlanadi.",
    { photo: "media/cam1.jpg", kb: [["✏️ Zonalarni chizish"]] });
  await sleep(1500);

  // 5 ---------------------------------------------------------------
  chapter(5, "Zonalarni chizish");
  await cap("«✏️ Zonalarni chizish» ni bosing — zona oynasi ochiladi.", 2600);
  await tap(button("✏️ Zonalarni chizish"));
  await zonesScene();
  chat("Camera AI", "bot · do'kon egasining telefoni", true);
  await msg("bot", "✅ Zonalar saqlandi. Tahlil 10–20 soniyada yangilanadi.");
  await sleep(1800);
  await card("Ko'p kamerali do'kon", "",
    ["Har bir kamera alohida qo'shiladi",
     "Har kamerada faqat <b>o'sha kamerada ko'rinadigan</b> zonalar chiziladi",
     "Masalan: javon kamerasi → JAVON · kassa kamerasi → KASSA + XODIM · eshik kamerasi → CHIQISH",
     "Do'kon bo'yicha 4 xil zona bo'lsa yetadi — tizim kameralarni o'zi bog'laydi"], 13500);

  // 6 ---------------------------------------------------------------
  chapter(6, "Ish vaqti va holat");
  chat("Camera AI", "bot · do'kon egasining telefoni", true);
  await cap("Do'kon ish vaqtini yozing — yopiq soatlarda tahlil o'chadi. Doim ochiq bo'lsa: /ishvaqti 24", 4600);
  await type("/ishvaqti 08-23");
  await msg("bot", `✅ «${STORE}» ish vaqti: 08-23`);
  await cap("Endi «📊 Holat» ni bosing:", 2200);
  await tap(button("📊 Holat", $("kbd")));
  await msg("me", "📊 Holat");
  await msg("bot", `🟢 #12 ${STORE} — ${UNTIL} gacha · kod ${CODE} · <b class="hl">kamera 1/1 onlayn</b> · egalar 1\n` +
    `   30 kunda signal: 0 (tasdiq 0, yolg'on 0)\n   📷 Kamera 1: zonalar ✅, <b class="hl">oxirgi kadr 3 s oldin</b>\n` +
    `   Zonalar: ✅ Javon (Kamera 1) · ✅ Kassa (Kamera 1) · ✅ Xodim (Kamera 1) · ✅ Chiqish (Kamera 1)`, { html: true });
  await cap("«kamera 1/1 onlayn», «oxirgi kadr … s oldin» va hamma zonalar ✅ — demak tizim <b>ishlayapti</b>.", 6500);

  // 7 ---------------------------------------------------------------
  chapter(7, "Kamera topilmasa");
  chat("Camera AI", "bot · do'kon egasining telefoni");
  keyboard(MENU);
  await cap("Agar 3-qadamdan keyin bot shunday javob bersa — server do'kon registratoriga yeta olmayapti:", 3600);
  await msg("bot", "❌ Registrator topilmadi. Tekshiring:\n• manzil to'g'rimi va do'kon routerida port ochilganmi (554 va ONVIF uchun 80/8000);\n• login va parol to'g'rimi;\n• registrator sozlamalarida RTSP yoki ONVIF yoqilganmi.\nQayta urinish: «➕ Kamera qo'shish».");
  await cap("Avval login va parolni tekshiring. To'g'ri bo'lsa, sabab ko'pincha — <b>routerda port ochilmagan</b>. 5 daqiqada tuzatamiz.", 6000);

  browser("2ip.ru", `<div class="sample">namuna — sayt ko'rinishi boshqacha bo'lishi mumkin</div>
    <div style="font-size:15px;color:#555;margin-top:30px">Ваш IP адрес:</div>
    <div style="font-size:40px;font-weight:700;margin:6px 0 20px;font-family:'DejaVu Sans Mono'" class="hl">85.12.34.56</div>
    <div style="color:#777">Провайдер: … · Страна: Uzbekistan</div>`);
  await cap("<b>1)</b> Telefonni do'kon <b>Wi-Fi</b>'iga ulang va <b>2ip.ru</b> saytini oching. Shu raqamni yozib oling.", 5200);

  browser("192.168.1.1", `<div class="sample">namuna — har routerda ko'rinishi boshqacha</div>
    <div class="rt"><h3>Router · Status</h3>
      <div class="row"><span>Internet holati</span><b>Ulangan</b></div>
      <div class="row"><span>WAN IP</span><b class="hl">85.12.34.56</b></div>
      <div class="row"><span>LAN IP</span><b>192.168.1.1</b></div></div>`);
  await cap("<b>2)</b> Routerga kiring: brauzerda 192.168.1.1 yoki 192.168.0.1 (parol router orqasidagi yorliqda). «WAN IP» ni toping.", 5600);
  await cap("WAN IP va 2ip.ru <b>bir xil</b> — demak do'konda <b>oq IP</b> bor, davom etamiz.", 3800);
  await cap("<b>Har xil</b> bo'lsa (masalan 100.64… yoki 10.…) — provayderdan <b>statik (oq) IP</b> so'rang yoki registratorda <b>DDNS</b> yoqing.", 6200);

  browser("192.168.1.1/forwarding", `<div class="sample">namuna — bo'lim nomi: Port Forwarding / Virtual Server / NAT</div>
    <div class="rt"><h3>Port Forwarding · Yangi qoida</h3>
      <div class="field"><label>Nomi</label><div id="f1"></div></div>
      <div class="field"><label>Tashqi port</label><div id="f2"></div></div>
      <div class="field"><label>Ichki IP (registrator)</label><div id="f3"></div></div>
      <div class="field"><label>Ichki port</label><div id="f4"></div></div>
      <div class="field"><label>Protokol</label><div id="f5"></div></div>
      <div class="rtbtn" id="rtsave">Saqlash</div></div>`);
  await cap("<b>3)</b> «Port Forwarding» bo'limida yangi qoida qo'shing: <b>tashqi port 8554 → registrator IP, port 554</b>.", 3200);
  await fill("f1", "camera"); await fill("f2", "8554");
  await cap("Registrator IP manzili — registrator menyusida: <b>Network → IPv4</b> (masalan 192.168.1.64).", 2800);
  await fill("f3", "192.168.1.64"); await fill("f4", "554"); await fill("f5", "TCP");
  await tap($("rtsave"));
  await cap("Saqlandi. Endi server registratorga internet orqali yeta oladi.", 3200);
  await card("⚠️ Xavfsizlik", "", ["Port ochilgach registratorga internetdan kirish mumkin bo'ladi",
    "Registratorning standart parolini (12345, admin…) <b>albatta</b> murakkab parolga almashtiring"], 8000);

  chat("Camera AI", "bot · do'kon egasining telefoni");
  keyboard(MENU);
  await cap("<b>4)</b> Botda yana «➕ Kamera qo'shish» → «🔍 Avtomatik». Port so'ralganda endi <b>8554</b> yozing.", 4800);
  await msg("bot", "RTSP port (odatda 554; bilmasangiz 554 yozing):", { delay: 200 });
  await type("8554");
  await msg("bot", "✅ Topildi: ONVIF, 3 ta kamera. Kerakli kameralarni tanlang (odam o'tadigan joylar: javon, kassa, eshik):",
    { kb: [["➕ Hammasini qo'shish (3)"]], delay: 1400 });
  await cap("Topildi! Keyin 4–6-boblardagidek davom etasiz.", 3500);

  // 8 ---------------------------------------------------------------
  chapter(8, "Sinov: o'zingiz tekshiring");
  await card("Sinov yurishi", "Egasining ko'z oldida qiling",
    ["1) Javondan biror narsa oling, javon oldida 3–5 soniya turing",
     "2) Kassaga bormasdan eshikka boring",
     "→ 10–20 soniyada egasining Telegram'iga <b>signal</b> kelishi kerak"], 9500);
  chat("Camera AI", "bot · do'kon egasining telefoni");
  keyboard(MENU);
  const alert = await msg("bot", `⚠️ Shubhali holat #1 — ${STORE}\nDaraja: 🟠 O'RTA\nKamera: Kamera 1\nVaqt: 08.12.2026 14:32:16\n` +
    "Sabab: Javon oldida turdi va kassadan o'tmay chiqishga yo'naldi\nJavonda: 5.0 s · Kassada: 0.0 s\n\n" +
    "Chapda — javon oldida, o'ngda — chiqishda. Videoni ko'rib, tasdiqlang.",
    { photo: "media/signal.jpg", kb: [["✅ Tasdiqlash", "❌ Yolg'on signal"]], delay: 300 });
  $("msgs").scrollTo({ top: alert.offsetTop - 10, behavior: "smooth" });
  await cap("Signal keldi: rasm (chapda — javon oldida, o'ngda — chiqishda), sabab va vaqt.", 6000);
  const vid = await msg("bot", "🎥 Hodisa #1 videosi", { video: "media/signal.mp4", delay: 200 });
  vid.vid.play();
  await cap("Keyin qisqa video keladi: AI ko'rgan zonalar va odam.", 9000);
  await cap("Bu <b>sinov</b> edi — egasi «❌ Yolg'on signal» ni bossin. Haqiqiy o'g'irlikda — «✅ Tasdiqlash».", 3600);
  const no = button("❌ Yolg'on signal");
  await tap(no);
  alert.kb.innerHTML = `<div class="r"><button>❌ yolg'on signal</button></div>`;
  await sleep(2600);
  await card("Ikkinchi sinov", "",
    ["1) Narsani oling", "2) Kassa oldida 5 soniyadan ko'proq turing (to'lagandek)", "3) Keyin chiqing",
     "→ Signal <b>kelmasligi</b> kerak"], 9000);

  // 9 ---------------------------------------------------------------
  chapter(9, "Egaga topshirish");
  await card("Egaga o'rgating", "",
    ["Signal kelganda: «✅ Tasdiqlash» yoki «❌ Yolg'on signal» — har doim bossin",
     "🔴 YUQORI · 🟠 O'RTA · 🟡 PAST — signal darajasi",
     "«📊 Holat» — obuna muddati, kameralar, signallar",
     "Sinov tugashiga 3 kun qolganda bot eslatadi",
     "To'lov sotuvchiga qilinadi, obunani sotuvchi uzaytiradi",
     "Signal — dalil emas: egasi videoni o'zi ko'rib qaror qiladi"], 17000, true);
  await card("Eshikka yozuv", "", ["Do'kon eshigiga <b>«Videokuzatuv olib boriladi»</b> yozuvini osing"], 5500);
  await card("Ketishdan oldin tekshiring", "",
    ["☑ Egasi botga ulangan", "☑ Registrator paroli almashtirilgan", "☑ Kerakli kameralar qo'shilgan",
     "☑ Zonalar polga chizilgan", "☑ Javon, Kassa, Xodim, Chiqish — hammasi ✅", "☑ /ishvaqti o'rnatilgan",
     "☑ 📊 Holat: «oxirgi kadr» yangi", "☑ Sinov: to'lamay chiqish → signal keldi", "☑ Sinov: to'lab chiqish → signal yo'q",
     "☑ Egasiga o'rgatildi, yozuv osildi"], 15000, true);
  chapter("✓", "Tayyor");
  await card("Tayyor! ✅", "", ["Savol bo'lsa — sotuvchiga yozing", "Batafsil: «Camera AI — sotuv agenti qo'llanmasi»"], 5000);
}

// ---------------------------------------------------------------- the real zone editor (server/miniapp.html)
async function zonesScene() {
  show("web");
  const f = $("frame");
  f.src = "/app?t=camera&id=1";
  await new Promise((r) => (f.onload = r));
  const w = f.contentWindow, d = w.document, q = (s) => d.querySelector(s);
  for (let i = 0; i < 50 && !q("#airow:not([hidden])"); i++) await sleep(100);
  await sleep(900);
  await cap("Bu — zona oynasi: kamera rasmi va zona turlari. Tepada <b>«🪄 AI chizsin»</b> tugmasi.", 4200);
  await tap(q("#ai"), f); q("#ai").click();
  await cap("AI kamera rasmiga qarab zonalarni o'zi chizadi (haqiqatda 20–40 soniya).", 3600);
  for (let i = 0; i < 80 && !q("#list li"); i++) await sleep(100);
  await sleep(600);
  await cap("Har bir zonani tekshiring: zona <b>POLDA</b>, odamning <b>oyog'i</b> turadigan joyda bo'lishi kerak.", 5400);
  await cap("Bu yerda AI xato qildi: «Eshik» zonasi eshikning <b>oynasida</b> — polda emas. Uni o'chiramiz.", 5000);
  const li = [...d.querySelectorAll("#list li")].find((x) => x.textContent.includes("Eshik"));
  const del = li.querySelector("button");
  await tap(del, f); del.click();
  d.scrollingElement.scrollTo({ top: 0, behavior: "smooth" }); await sleep(600);
  const exitKind = [...d.querySelectorAll("#kinds button")].find((b) => b.textContent === "Chiqish");
  await cap("«<b>Chiqish</b>» turini tanlang va eshik oldidagi <b>polda</b> 4 ta burchakni bosing.", 2600);
  await tap(exitKind, f); exitKind.click();
  const cv = q("#cv");
  for (const [x, y] of [[1065, 306], [1225, 306], [1240, 372], [1058, 372]]) {
    const r = cv.getBoundingClientRect(), fr = f.getBoundingClientRect();
    const cx = r.left + (x * r.width) / cv.width, cy = r.top + (y * r.height) / cv.height;
    await tapPoint(fr.left + cx * ZOOM, fr.top + cy * ZOOM);
    cv.dispatchEvent(new w.PointerEvent("pointerdown", { clientX: cx, clientY: cy, bubbles: true }));
    await sleep(250);
  }
  await cap("So'ng «<b>Zonani yopish</b>».", 1600);
  await tap(q("#close"), f); q("#close").click();
  await sleep(500);
  await cap("Pastda — do'kon bo'yicha holat: Javon, Kassa, Xodim, Chiqish — hammasi <b>✅</b> bo'lishi kerak.", 1200);
  q("#store").scrollIntoView({ behavior: "smooth", block: "center" });
  await sleep(4800);
  await cap("Hammasi to'g'ri — eng pastdagi «<b>Saqlash</b>» ni bosing.", 2600);
  const mb = q("#mainbtn");
  await tap(mb, f);
  w.__saved = new Promise((r) => (w.__onclose = r));
  mb.click();
  await w.__saved;
  await sleep(500);
}

window.__start = () => run().then(() => (window.__done = true)).catch((e) => { window.__error = String(e.stack || e); });
