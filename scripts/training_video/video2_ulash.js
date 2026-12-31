// 2-video: do'konda qadamma-qadam ulash. Bot texts and button names are copied from server/bot.py,
// server/alerts.py and app/notifier.py: if those change, update them here too (see README.md).
const OWNER = "bot · do'kon egasining telefoni";

async function run() {
  chapter("▶", "Camera AI · 2-video");
  await vcard("Camera AI · 2-video", "Do'konda qadamma-qadam ulash", [
    ["🎧 3 qismdan 2-qismi", "Assalomu alaykum! Bu ikkinchi video. Endi do'kondamiz va kameralarni botga qadamma-qadam ulaymiz."],
    ["🖼 Rasmlar va do'kon — chizilgan namuna", "Videodagi do'kon va odamlar chizilgan. Lekin bot xabarlari va tugmalar xuddi haqiqiy botdagidek."],
  ]);

  // 1 ---------------------------------------------------------------
  chapter(1, "Kodni oling");
  chat("Camera AI", "admin — sotuvchi");
  await say("Birinchi qadam do'konga borishdan oldin bo'ladi. Sotuvchiga do'kon nomini aytasiz. Sotuvchi botga mana bunday yozadi.",
    "Sotuvchi (admin) do'kon uchun <b>kod</b> yaratadi");
  await type(`/yangi ${STORE} | 14`);
  await msg("bot", `✅ Do'kon #12 «${STORE}» yaratildi.\nSinov muddati: 14 kun, ${UNTIL} gacha.\n\n` +
    `Do'kon egasiga yuboring:\n1) Botni oching\n2) Kodni yuboring: <b class="hl">${CODE}</b>`, { html: true });
  await say("Bot olti belgili kod beradi. O'n to'rt — bu o'n to'rt kunlik bepul sinov degani. Sotuvchi shu kodni sizga yuboradi.",
    "Bot <b>6 belgili kod</b> beradi · «| 14» = 14 kun bepul sinov");

  // 2 ---------------------------------------------------------------
  chapter(2, "Egasi botga ulanadi");
  chat("Camera AI", OWNER);
  await say("Do'konga keldingiz. Endi hamma ishni egasining telefonida qilamiz. Telegramda botni ochib, «Start» tugmasini bosing.",
    "<b>Egasining telefonida</b> botni oching va «Start» ni bosing");
  await msg("me", "/start");
  await msg("bot", "👋 Camera AI — do'koningizdagi o'g'irlikni aniqlovchi xizmat.\n\nSotuvchidan olgan 6 belgili kodni yuboring.\nSizning chat ID: 123456789");
  await say("Bot kodni so'rayapti. Sotuvchi bergan kodni yozib yuboring.", "Kodni yuboring");
  await type(CODE);
  await msg("bot", `✅ «${STORE}» do'koniga ulandingiz.\nObuna: ${UNTIL} gacha.\n\nEndi «➕ Kamera qo'shish» tugmasini bosing.`);
  keyboard(MENU);
  await say("Tayyor! Egasi do'konga ulandi. Pastda to'rtta menyu tugmasi paydo bo'ldi. Endi kameralarni ulaymiz.",
    "✅ Ulandi. Pastda <b>menyu tugmalari</b> paydo bo'ldi");

  // 3 ---------------------------------------------------------------
  chapter(3, "Kamera qo'shish");
  await say("«Kamera qo'shish» tugmasini bosing.", "«➕ Kamera qo'shish»");
  await tap(button("➕ Kamera qo'shish", $("kbd")));
  await msg("me", "➕ Kamera qo'shish");
  await msg("bot", "Kamera yoki registrator markasini tanlang:",
    { kb: [["🔍 Avtomatik — har qanday marka (tavsiya)"], ["Hikvision", "Dahua"], ["RTSP manzil (boshqa)"], ["EZVIZ / Hik-Connect bulut"]] });
  await say("Bot markani so'rayapti. Siz markani bilishingiz shart emas. Har doim eng yuqoridagi «Avtomatik» tugmasini bosing. Bot markani o'zi topadi.",
    "Har doim <b>«🔍 Avtomatik»</b> — markani bot o'zi topadi");
  await tap(button("🔍 Avtomatik — har qanday marka (tavsiya)"));
  await msg("bot", "Registrator (yoki kamera) manzili: tashqi IP yoki DDNS (masalan 85.12.34.56 yoki myshop.ddns.net):");
  await say("Endi bot to'rtta savol beradi. Birinchisi — manzil. Bu do'kon internetining oq ay-pi manzili. Uni qanday topishni yettinchi qismda ko'rsataman. Hozircha yozamiz.",
    "<b>Manzil</b> — do'konning oq IP manzili (qanday topish — 7-qismda)");
  await type("85.12.34.56");
  await msg("bot", "RTSP port (odatda 554; bilmasangiz 554 yozing):");
  await say("Ikkinchi savol — port. Port bu manzil ichidagi eshik raqamiga o'xshaydi. Odatda besh yuz ellik to'rt bo'ladi. Routerda boshqa port ochgan bo'lsangiz, o'shani yozasiz.",
    "<b>Port</b> — odatda 554");
  await type("554");
  await msg("bot", "Registrator logini (odatda admin):");
  await say("Uchinchi savol — registratorning logini. Ko'pincha «admin» bo'ladi.", "<b>Login</b> — ko'pincha admin");
  await type("admin");
  await msg("bot", "Registrator paroli:");
  await say("To'rtinchi savol — registratorning paroli. Uni egasidan yoki ustadan so'raysiz. Videoda parolni yashirdik.",
    "<b>Parol</b> — registratorniki (videoda yashirilgan)");
  await type("••••••••");
  await msg("bot", "🔍 Registrator qidirilmoqda: markasi va kameralar soni aniqlanadi (1–2 daqiqa)...");
  await say("Bot registratorni qidiryapti. Bu bir-ikki daqiqa davom etadi. Shoshilmang, kuting.", "⏳ 1–2 daqiqa kuting");

  // 4 ---------------------------------------------------------------
  chapter(4, "Kameralarni tanlang");
  await msg("bot", "✅ Topildi: ONVIF, 3 ta kamera. Kerakli kameralarni tanlang (odam o'tadigan joylar: javon, kassa, eshik):",
    { kb: [["➕ Hammasini qo'shish (3)"]], delay: 300 });
  await msg("bot", "Kamera 1", { photo: "media/cam1.jpg", kb: [["✅ Kamera 1 ni qo'shish"]], delay: 400 });
  await msg("bot", "Kamera 2", { photo: "media/cam2.jpg", kb: [["✅ Kamera 2 ni qo'shish"]], delay: 400 });
  await msg("bot", "Kamera 3", { photo: "media/cam3.jpg", kb: [["✅ Kamera 3 ni qo'shish"]], delay: 400 });
  await say("Topildi! Bot registratordagi hamma kameralarni rasmi bilan yubordi. Endi keraklilarini tanlaymiz.",
    "✅ Topildi — har bir kamera <b>rasmi bilan</b>");
  await say("Qaysi kamera kerak? Odam yuradigan joyni ko'radigan kamera kerak: javon, kassa va eshik. Ombor va ko'cha kameralari kerak emas. Masalan, uchinchi kamera omborni ko'rsatyapti, uni qo'shmaymiz.",
    "Kerak: <b>javon, kassa, eshik</b> · Kerak emas: ombor, ko'cha");
  await say("Bu do'konda birinchi kamera hamma joyni ko'radi: javonni ham, kassani ham, eshikni ham. Shuning uchun faqat birinchi kamerani qo'shamiz.",
    "Bu yerda 1-kamera hammasini ko'radi → faqat <b>1-kamera</b>");
  await tap(button("✅ Kamera 1 ni qo'shish"));
  await msg("bot", "✅ «Kamera 1» qo'shildi.\n\nEndi zonalarni chizing: JAVON, KASSA, CHIQISH (eshik) va kassir o'tiradigan joy (XODIM). Zonalar chizilgach tahlil avtomatik boshlanadi.",
    { photo: "media/cam1.jpg", kb: [["✏️ Zonalarni chizish"]] });
  await say("Kamera qo'shildi. Endi eng qiziq joyi — zonalarni chizish.", "✅ Qo'shildi. Endi — zonalar");

  // 5 ---------------------------------------------------------------
  chapter(5, "Zonalarni chizish");
  await say("Zona nima? Zona — bu polga chizilgan rangli joy. Tizim odamning oyog'i qaysi zonada turganiga qaraydi. Javon oldida turdimi, kassaga keldimi, eshikdan chiqdimi — shuni biladi.",
    "Zona = <b>polga</b> chizilgan joy. Tizim odamning <b>oyog'iga</b> qaraydi");
  await tap(button("✏️ Zonalarni chizish"));
  await zonesScene();
  chat("Camera AI", OWNER, true);
  await msg("bot", "✅ Zonalar saqlandi. Tahlil 10–20 soniyada yangilanadi.");
  await say("Zonalar saqlandi. O'n-yigirma soniyadan keyin tizim do'konni kuzata boshlaydi.", "✅ Saqlandi — 10–20 soniyada ishlay boshlaydi");
  await vcard("Ko'p kamerali do'kon", "", [
    ["Har bir kamera alohida qo'shiladi", "Agar do'konda bir nechta kamera bo'lsa-chi? Har bir kamera alohida qo'shiladi."],
    ["Har kamerada faqat <b>o'sha kamerada ko'rinadigan</b> zonalar", "Har bir kamerada faqat o'sha kamerada ko'rinadigan zonani chizasiz."],
    ["Javon kamerasi → JAVON · kassa kamerasi → KASSA + XODIM · eshik kamerasi → CHIQISH", "Masalan, javon kamerasida javon zonasi, kassa kamerasida kassa va kassir zonasi, eshik kamerasida chiqish zonasi."],
    ["Do'kon bo'yicha 4 xil zona bo'lsa yetadi", "Butun do'kon bo'yicha to'rt xil zona bo'lsa yetadi. Odamni kameradan kameraga tizimning o'zi kuzatadi."],
  ]);

  // 6 ---------------------------------------------------------------
  chapter(6, "Ish vaqti va holat");
  chat("Camera AI", OWNER, true);
  keyboard(MENU);
  await say("Endi do'kon ish vaqtini yozamiz. Masalan, ertalab sakkizdan kechqurun o'n birgacha. Do'kon yopiq paytda tizim dam oladi.",
    "Ish vaqti: <b>/ishvaqti 08-23</b> (doim ochiq bo'lsa: /ishvaqti 24)");
  await type("/ishvaqti 08-23");
  await msg("bot", `✅ «${STORE}» ish vaqti: 08-23`);
  await say("Endi «Holat» tugmasini bosib, hammasi ishlayotganini tekshiramiz.", "«📊 Holat» ni bosing");
  await tap(button("📊 Holat", $("kbd")));
  await msg("me", "📊 Holat");
  await msg("bot", `🟢 #12 ${STORE} — ${UNTIL} gacha · kod ${CODE} · <b class="hl">kamera 1/1 onlayn</b> · egalar 1\n` +
    `   30 kunda signal: 0 (tasdiq 0, yolg'on 0)\n   📷 Kamera 1: zonalar ✅, <b class="hl">oxirgi kadr 3 s oldin</b>\n` +
    `   Zonalar: ✅ Javon (Kamera 1) · ✅ Kassa (Kamera 1) · ✅ Xodim (Kamera 1) · ✅ Chiqish (Kamera 1)`, { html: true });
  await say("Uchta narsaga qarang. Bir: kamera onlayn. Ikki: oxirgi kadr bir necha soniya oldin kelgan. Uch: to'rtala zona yashil belgili. Uchalasi bo'lsa — tizim ishlayapti!",
    "✅ onlayn · ✅ oxirgi kadr yangi · ✅ 4 ta zona = <b>ishlayapti</b>");

  // 7 ---------------------------------------------------------------
  chapter(7, "Kamera topilmasa");
  chat("Camera AI", OWNER);
  keyboard(MENU);
  await say("Endi eng ko'p uchraydigan muammo. Uchinchi qadamdan keyin bot mana bunday javob berishi mumkin.", "Bot shunday desa-chi?");
  await msg("bot", "❌ Registrator topilmadi. Tekshiring:\n• manzil to'g'rimi va do'kon routerida port ochilganmi (554 va ONVIF uchun 80/8000);\n• login va parol to'g'rimi;\n• registrator sozlamalarida RTSP yoki ONVIF yoqilganmi.\nQayta urinish: «➕ Kamera qo'shish».");
  await say("Bu degani: serverimiz do'kon registratoriga yetib bora olmadi. Avval login va parolni yana bir bor tekshiring. To'g'ri bo'lsa, sababi ko'pincha routerda — eshik ochilmagan. Hozir uni ochamiz.",
    "Avval login/parolni tekshiring. To'g'ri bo'lsa — <b>routerda port ochamiz</b>");
  browser("2ip.ru", `<div class="sample">namuna — sayt ko'rinishi boshqacha bo'lishi mumkin</div>
    <div style="font-size:15px;color:#555;margin-top:30px">Ваш IP адрес:</div>
    <div style="font-size:40px;font-weight:700;margin:6px 0 20px;font-family:'DejaVu Sans Mono'" class="hl">85.12.34.56</div>
    <div style="color:#777">Провайдер: … · Страна: Uzbekistan</div>`);
  await say("Birinchi: telefonni do'kon vay-fayiga ulang va brauzerda «ikki ay-pi nuqta ru» saytini oching. U yerda raqam chiqadi. Shu raqamni qog'ozga yozib oling.",
    "<b>1)</b> Do'kon Wi-Fi'ida <b>2ip.ru</b> ni oching, raqamni yozib oling");
  browser("192.168.1.1", `<div class="sample">namuna — har routerda ko'rinishi boshqacha</div>
    <div class="rt"><h3>Router · Status</h3>
      <div class="row"><span>Internet holati</span><b>Ulangan</b></div>
      <div class="row"><span>WAN IP</span><b class="hl">85.12.34.56</b></div>
      <div class="row"><span>LAN IP</span><b>192.168.1.1</b></div></div>`);
  await say("Ikkinchi: routerga kiring. Brauzerga bir yuz to'qson ikki, nuqta, bir yuz oltmish sakkiz, nuqta, bir, nuqta, bir deb yozing. Router paroli odatda router orqasidagi qog'ozda bo'ladi.",
    "<b>2)</b> Brauzerda <b>192.168.1.1</b> yoki <b>192.168.0.1</b> · parol — router orqasida");
  await say("Routerda «WAN ay-pi» degan qatorni toping. Uni saytdagi raqam bilan solishtiring. Ikkalasi bir xil bo'lsa — ajoyib, do'konda oq ay-pi bor. Har xil bo'lsa — uchinchi videoni ko'ring, u yerda yechimi bor.",
    "WAN IP = 2ip.ru → <b>oq IP bor</b> ✅ · Har xil → 3-video");
  browser("192.168.1.1/forwarding", `<div class="sample">namuna — bo'lim nomi: Port Forwarding / Virtual Server / NAT</div>
    <div class="rt"><h3>Port Forwarding · Yangi qoida</h3>
      <div class="field"><label>Nomi</label><div id="f1"></div></div>
      <div class="field"><label>Tashqi port</label><div id="f2"></div></div>
      <div class="field"><label>Ichki IP (registrator)</label><div id="f3"></div></div>
      <div class="field"><label>Ichki port</label><div id="f4"></div></div>
      <div class="field"><label>Protokol</label><div id="f5"></div></div>
      <div class="rtbtn" id="rtsave">Saqlash</div></div>`);
  await say("Uchinchi: routerda «Port Forwarding» bo'limini toping. Ba'zi routerlarda «Virtual Server» yoki «NAT» deb yoziladi. Yangi qoida qo'shamiz.",
    "<b>3)</b> «Port Forwarding» (Virtual Server / NAT) → yangi qoida");
  await fill("f1", "camera");
  await fill("f2", "8554");
  await say("Tashqi port — sakkiz ming besh yuz ellik to'rt. Bu internet tomonidagi eshik.", "Tashqi port: <b>8554</b>");
  await fill("f3", "192.168.1.64");
  await say("Ichki ay-pi — registratorning manzili. Uni registrator menyusidan topasiz: «Tarmoq» bo'limida yoziladi.",
    "Ichki IP — registratorniki (menyu → Tarmoq / Network)");
  await fill("f4", "554");
  await fill("f5", "TCP");
  await say("Ichki port — besh yuz ellik to'rt. Protokol — TCP. Va «Saqlash» tugmasini bosing.", "Ichki port: <b>554</b> · TCP · Saqlash");
  await tap($("rtsave"));
  await vcard("⚠️ Xavfsizlik", "", [
    ["Port ochilgach registratorga internetdan kirish mumkin bo'ladi", "Muhim! Port ochilgandan keyin registratorga internetdan kirish mumkin bo'ladi."],
    ["Standart parolni (12345, admin…) <b>albatta</b> murakkab parolga almashtiring", "Shuning uchun registrator paroli oddiy bo'lmasin. Bir-ikki-uch-to'rt-besh kabi parolni albatta murakkab parolga almashtiring."],
  ]);
  chat("Camera AI", OWNER);
  keyboard(MENU);
  await say("To'rtinchi: botga qaytamiz. Yana «Kamera qo'shish», keyin «Avtomatik». Bu safar port so'ralganda sakkiz ming besh yuz ellik to'rt yozamiz.",
    "<b>4)</b> Botda qaytadan → Avtomatik → port <b>8554</b>");
  await msg("bot", "RTSP port (odatda 554; bilmasangiz 554 yozing):", { delay: 200 });
  await type("8554");
  await msg("bot", "✅ Topildi: ONVIF, 3 ta kamera. Kerakli kameralarni tanlang (odam o'tadigan joylar: javon, kassa, eshik):",
    { kb: [["➕ Hammasini qo'shish (3)"]], delay: 1400 });
  await say("Topildi! Endi to'rtinchi qadamdan boshlab xuddi oldingidek davom etasiz.", "✅ Topildi! 4-qadamdan davom etasiz");

  // 8 ---------------------------------------------------------------
  chapter(8, "Sinov: o'zingiz tekshiring");
  await vcard("Sinov yurishi", "Egasining ko'z oldida qiling", [
    ["1) Javondan biror narsa oling, javon oldida 3–5 soniya turing", "Endi tizimni o'zingiz sinab ko'rasiz. Egasi ko'rib tursin. Javondan biror narsa oling va javon oldida uch-besh soniya turing."],
    ["2) Kassaga bormasdan eshikka boring", "Keyin kassaga bormasdan, to'g'ri eshikka boring. Xuddi o'g'ridek."],
    ["→ 10–20 soniyada egasiga <b>signal</b> keladi", "O'n-yigirma soniyada egasining Telegramiga xabar kelishi kerak."],
  ]);
  chat("Camera AI", OWNER);
  keyboard(MENU);
  const alert = await msg("bot", `⚠️ Shubhali holat #1 — ${STORE}\nDaraja: 🟠 O'RTA\nKamera: Kamera 1\nVaqt: 08.12.2026 14:32:16\n` +
    "Sabab: Javon oldida turdi va kassadan o'tmay chiqishga yo'naldi\nJavonda: 5.0 s · Kassada: 0.0 s\n\n" +
    "Chapda — javon oldida, o'ngda — chiqishda. Videoni ko'rib, tasdiqlang.",
    { photo: "media/signal.jpg", kb: [["✅ Tasdiqlash", "❌ Yolg'on signal"]], delay: 300 });
  $("msgs").scrollTo({ top: alert.offsetTop - 10, behavior: "smooth" });
  await say("Mana, xabar keldi! Rasmning chap tomonida odam javon oldida, o'ng tomonida eshik oldida. Pastida sababi va vaqti yozilgan.",
    "🔔 Signal: chapda — javon oldida, o'ngda — chiqishda");
  const vid = await msg("bot", "🎥 Hodisa #1 videosi", { video: "media/signal.mp4", delay: 200 });
  vid.vid.play();
  await say("Keyin qisqa video keladi. Unda sun'iy intellekt nimani ko'rgani ko'rinadi: zonalar va odam.", "🎥 Keyin qisqa video keladi");
  await sleep(3500);
  await say("Bu sinov edi, haqiqiy o'g'ri emas. Shuning uchun egasi «Yolg'on signal» tugmasini bossin. Haqiqiy o'g'irlik bo'lsa — «Tasdiqlash».",
    "Sinov edi → «❌ Yolg'on signal» · Haqiqiy bo'lsa → «✅ Tasdiqlash»");
  await tap(button("❌ Yolg'on signal"));
  alert.kb.innerHTML = `<div class="r"><button>❌ yolg'on signal</button></div>`;
  await vcard("Ikkinchi sinov", "", [
    ["1) Narsani oling", "Endi ikkinchi sinov. Yana narsani oling."],
    ["2) Kassa oldida 5 soniyadan ko'proq turing (to'lagandek)", "Bu safar kassaga boring va besh soniyadan ko'proq turing, xuddi pul to'layotgandek."],
    ["3) Keyin chiqing → signal <b>kelmasligi</b> kerak", "Keyin chiqing. Bu safar xabar kelmasligi kerak. Chunki siz kassadan o'tdingiz."],
  ]);

  // 9 ---------------------------------------------------------------
  chapter(9, "Egaga topshirish");
  await vcard("Egaga o'rgating", "", [
    ["Signal kelsa: «✅ Tasdiqlash» yoki «❌ Yolg'on signal» — har doim bossin", "Ketishdan oldin egasiga o'rgating. Xabar kelganda har doim bitta tugmani bossin: tasdiqlash yoki yolg'on signal. Bu tizimni yaxshilaydi."],
    ["🔴 YUQORI · 🟠 O'RTA · 🟡 PAST — signal darajasi", "Xabarlar uch xil bo'ladi: qizil — yuqori, to'q sariq — o'rta, sariq — past, tekshirib ko'ring degani."],
    ["«📊 Holat» — obuna, kameralar, signallar", "«Holat» tugmasida obuna muddati va kameralar holati ko'rinadi."],
    ["Sinov tugashiga 3 kun qolganda bot eslatadi · to'lov sotuvchiga", "Bepul sinov tugashiga uch kun qolganda bot eslatadi. To'lov sotuvchiga qilinadi."],
    ["Signal — dalil emas: egasi videoni o'zi ko'rib qaror qiladi", "Va eng muhimi: xabar — bu dalil emas. Egasi videoni o'zi ko'rib, keyin qaror qiladi."],
  ], true);
  await vcard("Eshikka yozuv", "", [["Do'kon eshigiga <b>«Videokuzatuv olib boriladi»</b> yozuvini osing", "Do'kon eshigiga «Videokuzatuv olib boriladi» degan yozuvni osishni unutmang."]]);
  await vcard("Ketishdan oldin tekshiring", "", [
    ["☑ Egasi botga ulangan · registrator paroli murakkab", "Ketishdan oldin oxirgi tekshiruv. Egasi botga ulanganmi, registrator paroli murakkabmi?"],
    ["☑ Kerakli kameralar qo'shilgan · zonalar polga chizilgan", "Kerakli kameralar qo'shilganmi, zonalar polga chizilganmi?"],
    ["☑ 4 ta zona ✅ · /ishvaqti · 📊 Holat: oxirgi kadr yangi", "To'rtta zona yashilmi, ish vaqti yozilganmi, holatda oxirgi kadr yangimi?"],
    ["☑ Sinov: to'lamay chiqdi → signal · to'lab chiqdi → signal yo'q", "Ikkala sinov to'g'ri chiqdimi?"],
    ["☑ Egasiga o'rgatildi, yozuv osildi", "Egasiga o'rgatdingizmi, yozuvni osdingizmi?"],
  ], true);
  chapter("✓", "Tayyor");
  await vcard("Tayyor! ✅", "", [
    ["Muammo chiqsa — 3-video: muammolar va yechimlar", "Hammasi bo'lsa — tabriklayman, do'kon ulandi! Agar biror joyda muammo chiqsa, uchinchi videoni ko'ring. U yerda har bir muammoning yechimi bor."],
  ]);
}

// ---------------------------------------------------------------- the real zone editor (server/miniapp.html)
async function zonesScene() {
  show("web");
  const f = $("frame");
  f.src = "/app?t=camera&id=1";
  await new Promise((r) => (f.onload = r));
  const w = f.contentWindow, d = w.document, q = (s) => d.querySelector(s);
  for (let i = 0; i < 50 && !q("#airow:not([hidden])"); i++) await sleep(100);
  await sleep(600);
  await say("Zona oynasi ochildi. Tepada «AI chizsin» tugmasi bor. Uni bossangiz, sun'iy intellekt zonalarni o'zi chizadi.",
    "Tepada <b>«🪄 AI chizsin»</b> — zonalarni AI o'zi chizadi");
  await tap(q("#ai"), f); q("#ai").click();
  await say("Kutamiz. Haqiqiy botda bu yigirma-qirq soniya davom etadi.", "⏳ Haqiqatda 20–40 soniya");
  for (let i = 0; i < 80 && !q("#list li"); i++) await sleep(100);
  await sleep(400);
  await say("Chizdi! Endi siz tekshirasiz. Qoida bitta: zona polda bo'lishi kerak, odamning oyog'i turadigan joyda. Devorda yoki javonning o'zida emas.",
    "Qoida: zona <b>POLDA</b>, oyoq turadigan joyda");
  await say("Qarang, bu yerda sun'iy intellekt xato qildi. «Eshik» zonasini eshik oynasiga chizibdi, polga emas. Odamning oyog'i oynada turmaydi-ku! Uni o'chiramiz.",
    "Xato: «Eshik» — oynada, polda emas → <b>o'chiramiz</b>");
  const li = [...d.querySelectorAll("#list li")].find((x) => x.textContent.includes("Eshik"));
  const del = li.querySelector("button");
  await tap(del, f); del.click();
  d.scrollingElement.scrollTo({ top: 0, behavior: "smooth" }); await sleep(600);
  const exitKind = [...d.querySelectorAll("#kinds button")].find((b) => b.textContent === "Chiqish");
  await say("Endi o'zimiz chizamiz. Qizil «Chiqish» tugmasini bosing. Keyin eshik oldidagi polda to'rtta burchakni barmoq bilan bosing.",
    "«<b>Chiqish</b>» → eshik oldidagi polda <b>4 ta burchak</b>");
  await tap(exitKind, f); exitKind.click();
  const cv = q("#cv");
  for (const [x, y] of [[1065, 306], [1225, 306], [1240, 372], [1058, 372]]) {
    const r = cv.getBoundingClientRect(), fr = f.getBoundingClientRect();
    const cx = r.left + (x * r.width) / cv.width, cy = r.top + (y * r.height) / cv.height;
    await tapPoint(fr.left + cx * ZOOM, fr.top + cy * ZOOM);
    cv.dispatchEvent(new w.PointerEvent("pointerdown", { clientX: cx, clientY: cy, bubbles: true }));
    await sleep(250);
  }
  await say("To'rtta nuqta qo'ydik. Endi «Zonani yopish» tugmasini bosing.", "«<b>Zonani yopish</b>»");
  await tap(q("#close"), f); q("#close").click();
  await sleep(400);
  q("#store").scrollIntoView({ behavior: "smooth", block: "center" });
  await say("Pastga qarang. Do'kon bo'yicha to'rtta zona bor: javon, kassa, xodim va chiqish. Hammasining yonida yashil belgi bo'lishi kerak.",
    "Pastda: Javon, Kassa, Xodim, Chiqish — hammasi <b>✅</b>");
  await say("Hammasi to'g'ri. Eng pastdagi ko'k «Saqlash» tugmasini bosing.", "«<b>Saqlash</b>»");
  const mb = q("#mainbtn");
  await tap(mb, f);
  w.__saved = new Promise((r) => (w.__onclose = r));
  mb.click();
  await w.__saved;
  await sleep(400);
}
