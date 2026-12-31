// 1-video: do'konga borishdan oldin (tayyorgarlik). Spoken lines are in say("...") — voice.py reads them.
const CHAIN = [
  { i: "📹", t: "Kamera", s: "do'konni ko'radi" },
  { i: "📼", t: "Registrator", s: "videoni yozadigan quti (kassa yonida yoki shkafda)" },
  { i: "📶", t: "Router", s: "internet beradigan quti, vay-fay ham shundan" },
  { i: "🌐", t: "Internet", s: "do'konning «oq IP» manzili orqali" },
  { i: "🤖", t: "Camera AI server", s: "sun'iy intellekt videoni ko'radi" },
  { i: "📲", t: "Egasining Telegrami", s: "rasm va video bilan xabar" },
];

async function run() {
  chapter("1", "Do'konga borishdan oldin");
  await vcard("Camera AI · 1-video", "Do'konga borishdan oldin: tayyorgarlik", [
    ["🎧 Ovozli o'quv videosi, 3 qismdan 1-qismi", "Assalomu alaykum! Bu Camera AI bo'yicha birinchi video. Do'konga borishdan oldin nimalarni bilib olish kerakligini o'rganamiz."],
    ["⏱ Oldindan bilsangiz — do'konda 30 daqiqada tayyor", "Agar shularni oldindan bilsangiz, do'konda hammasi taxminan yarim soatda tayyor bo'ladi. Bilmasangiz, butun kun ketishi mumkin."],
  ]);

  // ------------------------------------------------------------ how it works
  chapter("1", "Tizim qanday ishlaydi");
  board(`<div class="sh"><h2>Hammasi — bitta zanjir</h2>${flowHtml(CHAIN)}</div>`);
  await say("Avval tizim qanday ishlashini oddiy qilib tushuntiraman. Hammasi bitta zanjirga o'xshaydi.", "Hammasi — <b>bitta zanjir</b>. Bitta halqa uzilsa, ishlamaydi.");
  lit("fb0"); await say("Birinchi halqa — kamera. U do'konni ko'rib turadi.");
  lit("fb1"); await say("Kameradan video kabel orqali registratorga boradi. Registrator — bu videoni yozib turadigan kichkina quti. Odatda kassa yonida yoki shkaf ichida turadi, unga monitor ulangan bo'lishi mumkin.");
  lit("fb2"); await say("Registrator kabel bilan routerga ulangan. Router — do'konga internet beradigan quti. Vay-fay ham shundan tarqaladi.");
  lit("fb3"); await say("Router orqali video internetga chiqadi. Buning uchun do'kon internetining o'z manzili bo'lishi kerak. Biz uni «oq ay-pi» deymiz. Bu xuddi uyning ko'cha raqamiga o'xshaydi: raqam bo'lmasa, pochta uyni topa olmaydi.");
  lit("fb4"); await say("Internet orqali video bizning serverimizga yetib boradi. Server videoni sun'iy intellekt bilan ko'radi.");
  lit("fb5"); await say("Kimdir javondan narsa olib, to'lamasdan chiqib ketsa, server egasining Telegramiga rasm va video yuboradi.");
  lit("");
  await say("Esda tuting: zanjirning bitta halqasi uzilsa, tizim ishlamaydi. Shuning uchun har bir halqani do'konga borishdan oldin telefon orqali tekshirib olamiz.", "Har bir halqani <b>oldindan</b> telefonda tekshiramiz.");

  // ------------------------------------------------------------ the phone call
  chapter("2", "Egasiga 5 ta savol");
  sheet("📞 Egasiga qo'ng'iroq: 5 ta savol");
  await say("Do'konga borishdan bir kun oldin egasiga qo'ng'iroq qiling va beshta savol bering.", "Borishdan <b>bir kun oldin</b> qo'ng'iroq qiling.");
  await row("1", "<b>Registrator bormi?</b> Kameralar yozib boriladigan quti",
    "Birinchi savol: registrator bormi? Ya'ni videoni yozib turadigan quti bormi? Agar do'konda registratorsiz, faqat vay-fay kameralar bo'lsa, buni oldindan biling. Bunday kameralar haqida uchinchi videoda alohida gapiramiz.");
  await row("2", "<b>Registrator logini va paroli</b> esdami? Bo'lmasa — <b>ustaning raqami</b>",
    "Ikkinchi savol: registratorning login va paroli esingizdami? Odatda login «admin» bo'ladi. Agar egasi parolni bilmasa, kamerani o'rnatgan ustaning telefon raqamini so'rang. Usta odatda parolni biladi.");
  await row("3", "<b>Internet bormi?</b> Qaysi provayder? Kabelmi yoki uyali modem?",
    "Uchinchi savol: do'konda internet bormi va qaysi provayder? Internet kabel orqali keladimi yoki sim-kartali modemdanmi? Bu juda muhim. Sim-kartali modemda ko'pincha oq ay-pi bo'lmaydi.");
  await row("4", "<b>Router paroli</b>ni bilasizmi? Provayderning raqami bormi?",
    "To'rtinchi savol: router parolini bilasizmi? Odatda u router orqasidagi yorliqda yozilgan bo'ladi. Bo'lmasa, provayderning telefon raqamini tayyorlab qo'ysin.");
  await row("5", "<b>Kameralar nechta</b>, javon, kassa va eshik ko'rinadimi?",
    "Beshinchi savol: kameralar nechta va ular javonni, kassani va eshikni ko'radimi? Agar eshik yoki kassa umuman ko'rinmasa, tizim to'liq ishlay olmaydi.");
  await row("tip", "Egasiga ayting: <b>Telegram tayyor</b> bo'lsin, internet va registrator <b>yoqiq</b> tursin",
    "Oxirida egasiga ayting: men kelganimda telefoningizda Telegram bo'lsin, do'kon interneti va registrator yoqilgan tursin.");

  // ------------------------------------------------------------ what to take
  chapter("3", "O'zingiz bilan oling");
  await vcard("🎒 O'zingiz bilan oling", "", [
    ["📱 Telefon: Telegram va mobil internet bilan", "O'zingiz bilan nimalarni olasiz? Birinchisi — telefon. Unda Telegram va mobil internet bo'lsin. Do'kon interneti ishlamasa ham, siz botga yoza olasiz."],
    ["🔋 Zaryadlangan powerbank", "Ikkinchisi — zaryadlangan powerbank. Ish uzoq cho'zilishi mumkin."],
    ["🔌 LAN kabel, 2–3 metr", "Uchinchisi — ikki-uch metrli LAN kabel. Ba'zan registrator routerga ulanmagan bo'ladi. Shu kabel bilan ulab qo'yasiz."],
    ["🔑 Sotuvchidan olingan 6 belgili do'kon kodi", "To'rtinchisi — sotuvchidan olingan olti belgili do'kon kodi. Usiz egasi botga ulana olmaydi."],
    ["📝 Qog'oz va ruchka", "Beshinchisi — qog'oz va ruchka. Ay-pi manzil, parol va portlarni yozib olasiz."],
    ["🪧 «Videokuzatuv olib boriladi» yozuvi", "Va oltinchisi — «Videokuzatuv olib boriladi» degan yozuv. Uni do'kon eshigiga osamiz."],
  ], true);

  // ------------------------------------------------------------ plan by the answers
  chapter("4", "Javoblarga qarab reja");
  board(`<div class="sh"><h2>🚦 Javoblarga qarab reja</h2>
    <div class="tl" id="g"><span class="dot" style="background:#2fa84f"></span><div><b>Hammasi bor</b> — registrator, parol, kabel internet, router paroli.<br>→ Borasiz, 30 daqiqada ulaysiz (2-video).</div></div>
    <div class="tl" id="y"><span class="dot" style="background:#ffb020"></span><div><b>Parol yoki router paroli yo'q.</b><br>→ Baribir borasiz, lekin ustani yoki provayderni oldindan topib qo'ying (3-video).</div></div>
    <div class="tl" id="r"><span class="dot" style="background:#e0281e"></span><div><b>Internet yo'q</b> yoki faqat sim-kartali modem.<br>→ Avval egasi provayderdan <b>kabel internet + oq IP</b> buyurtma qiladi. Keyin borasiz.</div></div></div>`);
  await say("Egasining javoblariga qarab reja tuzamiz. Xuddi svetofordagidek: yashil, sariq va qizil.", "Javoblarga qarab: 🟢 yashil · 🟡 sariq · 🔴 qizil");
  lit("g"); await say("Yashil: registrator bor, parol bor, kabel internet bor, router paroli bor. Ajoyib! Borasiz va ikkinchi videodagidek yarim soatda ulaysiz.");
  lit("y"); await say("Sariq: registrator va internet bor, lekin parolni hech kim bilmaydi. Baribir borasiz, lekin ustaning yoki provayderning raqamini oldindan topib qo'ying. Uchinchi videoda buning hamma yechimlari bor.");
  lit("r"); await say("Qizil: do'konda internet yo'q, yoki faqat sim-kartali modem. Bunda hozir borishdan foyda yo'q. Avval egasi provayderdan kabel internet va oq ay-pi buyurtma qilsin. Internet o'rnatilgach borasiz.");
  lit("");
  await vcard("Tayyorgarlik — tayyor ✅", "", [
    ["📞 5 ta savol · 🎒 6 ta narsa · 🚦 reja", "Tayyorgarlik shu: beshta savol, oltita narsa va svetofor rejasi."],
    ["▶ 2-video: do'konda qadamma-qadam ulash", "Ikkinchi videoda do'konga borib, qadamma-qadam ulashni ko'ramiz. Ko'rishguncha!"],
  ]);
}
