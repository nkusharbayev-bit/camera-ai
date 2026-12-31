// 3-video: muammolar va yechimlar. Every problem: belgisi → sababi → 1-yo'l → 2-yo'l → bo'lmasa.
// Menu pictures are generic (no brand): each model looks a little different, and the video says so.
const MENU3 = [["📷 Kameralar", "➕ Kamera qo'shish"], ["📊 Holat", "🎬 Sinov videosi"]];

function ipCompare(wan, site, same) {
  return `<div style="display:flex;gap:8px">
    <div class="fbox" style="flex:1;display:block"><small>Router: WAN IP</small><b style="font-family:'DejaVu Sans Mono';font-size:17px">${wan}</b></div>
    <div class="fbox" style="flex:1;display:block"><small>2ip.ru</small><b style="font-family:'DejaVu Sans Mono';font-size:17px">${site}</b></div></div>
    <div style="text-align:center;font-size:17px;margin-top:6px;font-weight:700;color:${same ? "#2fa84f" : "#e0281e"}">${same ? "= bir xil → oq IP bor ✅" : "≠ har xil → oq IP yo'q ❌"}</div>`;
}

async function run() {
  chapter("▶", "Camera AI · 3-video");
  await vcard("Camera AI · 3-video", "Muammolar va yechimlar", [
    ["🎧 3 qismdan 3-qismi", "Assalomu alaykum! Bu uchinchi video. Do'konda nimadir ishlamay qolsa nima qilish kerakligini o'rganamiz."],
    ["Har bir muammo: 🔎 belgisi → ❓ sababi → ✅ yechimlari → ⛔ bo'lmasa", "Har bir muammoni bir xil tartibda ko'ramiz: belgisi, sababi, birinchi yo'l, ikkinchi yo'l, va hech biri bo'lmasa nima qilish kerak."],
    ["Qoida: <b>hech narsani buzmang, reset qilmang</b>, shoshilmang", "Bitta oltin qoida: hech qachon routerni yoki registratorni zavod sozlamalariga qaytarmang. Ya'ni reset qilmang. Shoshilmang, bir qadamdan keyin keyingisiga o'ting."],
  ]);

  // 1 ------------------------------------------------------------ no internet / Wi-Fi
  chapter(1, "Do'konda Wi-Fi yo'q");
  sheet("1. Do'konda Wi-Fi yoki internet yo'q", flowHtml([
    { i: "📼", t: "Registrator" }, { i: "📶", t: "Router", s: "kabel bilan ulanadi — Wi-Fi shart emas" },
    { i: "🌐", t: "Internet" }], 1));
  await row("sign", "Egasi: «bizda Wi-Fi yo'q» yoki internet ishlamayapti",
    "Birinchi muammo: egasi «bizda vay-fay yo'q» deydi.", "Muammo: Wi-Fi yo'q");
  await row("tip", "Wi-Fi <b>shart emas</b>. Registrator routerga <b>kabel</b> bilan ulanadi",
    "Birinchi bilib oling: bizga vay-fay shart emas. Registrator routerga oddiy kabel bilan ulanadi. Demak vay-fay paroli ham kerak emas.");
  await row("fix", "<b>1-yo'l.</b> Router bor-u, registrator ulanmagan → olib kelgan <b>LAN kabel</b> bilan ulang",
    "Birinchi yo'l. Agar routerda internet bor-u, registrator ulanmagan bo'lsa, olib kelgan kabelingiz bilan registratorni routerning bo'sh uyasiga ulang. Uyalar odatda sariq rangda bo'ladi.");
  await row("fix", "<b>2-yo'l.</b> Internet umuman yo'q → egasi provayderdan <b>kabel internet + oq IP</b> buyurtma qiladi",
    "Ikkinchi yo'l. Agar do'konda internet umuman yo'q bo'lsa, egasi provayderga qo'ng'iroq qilib, kabel internet o'tkazishni so'raydi. Va albatta «oq ay-pi kerak» deb aytadi.");
  await row("warn", "Sim-kartali <b>4G modem</b> odatda oq IP bermaydi",
    "Diqqat! Sim-kartali modem ko'pincha yordam bermaydi. Chunki uyali aloqa operatorlari odatda oq ay-pi bermaydi. Agar faqat modem bo'lsa, operatordan «statik ay-pi xizmati bormi» deb so'rang.");
  await row("stop", "Internet o'rnatilguncha ulab bo'lmaydi → egasi bilan kunni kelishib, keyin qaytasiz",
    "Hech biri bo'lmasa: internet o'rnatilmaguncha ulab bo'lmaydi. Egasi bilan kunni kelishib, internet o'rnatilgandan keyin qaytib kelasiz.");

  // 2 ------------------------------------------------------------ no public IP
  chapter(2, "Oq IP yo'q");
  sheet("2. Oq IP yo'q", ipCompare("100.64.12.7", "213.230.95.18", false));
  await row("sign", "Router WAN IP ≠ 2ip.ru · yoki WAN IP <b>100.64…</b>, <b>10.…</b>, <b>172.16–31…</b>, <b>192.168…</b> bilan boshlanadi",
    "Ikkinchi muammo: oq ay-pi yo'q. Qanday bilasiz? Routerdagi WAN ay-pi saytdagi raqam bilan bir xil emas. Yoki WAN ay-pi yuz, nuqta, oltmish to'rt, yoki o'n, yoki bir yuz to'qson ikki bilan boshlanadi.",
    "Muammo: oq IP yo'q");
  await row("why", "Provayder bitta manzilni ko'p uyga bo'lib beradi — server do'konni topa olmaydi",
    "Nega bunday bo'ladi? Provayder bitta manzilni ko'p uyga bo'lib beradi. Xuddi bitta ko'p qavatli uyning bitta raqami bordek, xonadon raqami yo'q. Server do'konni topa olmaydi.");
  await row("fix", "<b>1-yo'l.</b> Provayderga qo'ng'iroq: <b>«Statik (oq) IP kerak»</b>. Odatda oyiga kichik to'lov",
    "Birinchi yo'l. Egasi provayderga qo'ng'iroq qilib aytadi: «Menga statik oq ay-pi kerak». Ko'p provayderlar buni oyiga kichik to'lovga beradi. Ba'zan bir kunda yoqib berishadi.");
  await row("tip", "DDNS faqat IP <b>oq, lekin o'zgarib turadigan</b> bo'lsa yordam beradi",
    "Eslatma: di-di-en-es degan narsa bor. U faqat ay-pi oq bo'lsa-yu, vaqti-vaqti bilan o'zgarib tursa yordam beradi. Oq ay-pi umuman yo'q bo'lsa, di-di-en-es yordam bermaydi.");
  await row("stop", "Provayder oq IP bermasa — <b>hozircha ulab bo'lmaydi</b>. Egasiga halol ayting, sotuvchiga xabar bering",
    "Hech biri bo'lmasa: provayder oq ay-pi bermasa, hozircha bu do'konni ulab bo'lmaydi. Egasiga halol ayting va sotuvchiga xabar bering. Bunday do'konlar uchun boshqa yo'l ustida ishlayapmiz.");

  // 3 ------------------------------------------------------------ router password
  chapter(3, "Router paroli yo'q");
  sheet("3. Router paroli esda yo'q", `<div class="fbox" style="display:block;background:#fafafa;border-style:dashed">
    <small>Router orqasidagi yorliq (namuna)</small>
    <div class="inp2" style="display:flex;justify-content:space-between"><span>Admin manzil</span><b style="font-family:'DejaVu Sans Mono'">192.168.1.1</b></div>
    <div style="display:flex;justify-content:space-between"><span>Login / Username</span><b style="font-family:'DejaVu Sans Mono'">admin</b></div>
    <div style="display:flex;justify-content:space-between"><span>Parol / Password</span><b style="font-family:'DejaVu Sans Mono'" class="hl">x7Kp2m9Q</b></div></div>`);
  await row("sign", "Routerga kirishda parol so'raydi, hech kim bilmaydi",
    "Uchinchi muammo: routerga kirmoqchisiz, lekin parolni hech kim bilmaydi.", "Muammo: router paroli yo'q");
  await row("fix", "<b>1-yo'l.</b> Routerni ag'daring: orqasidagi <b>yorliqda</b> login va parol",
    "Birinchi yo'l. Routerni ehtiyotkorlik bilan ag'daring. Orqasidagi yorliqda manzil, login va parol yozilgan bo'ladi. Ko'pincha shu parol ishlaydi.");
  await row("fix", "<b>2-yo'l.</b> Provayderga qo'ng'iroq: router parolini yoki port ochishni so'rang",
    "Ikkinchi yo'l. Provayderga qo'ng'iroq qiling. Ular parolni aytadi, yoki portni o'zlari ochib berishi mumkin. Ularga aytasiz: «Sakkiz ming besh yuz ellik to'rt portni registratorning besh yuz ellik to'rt portiga ochib bering».");
  await row("stop", "Routerni <b>reset qilmang</b>! Internet sozlamalari o'chadi, do'kon internetsiz qoladi",
    "Hech qachon routerni reset qilmang! Reset qilsangiz, internet sozlamalari o'chib ketadi va do'kon internetsiz qoladi. Keyin faqat provayder tiklay oladi.");

  // 4 ------------------------------------------------------------ two routers
  chapter(4, "Ikki router");
  sheet("4. Ikkita router (modem + Wi-Fi router)", flowHtml([
    { i: "📼", t: "Registrator", s: "192.168.1.64" }, { i: "📶", t: "Wi-Fi router", s: "WAN IP: 192.168.0.105 — oq emas!" },
    { i: "📦", t: "Provayder modemi", s: "WAN IP: 213.230.95.18 — oq" }, { i: "🌐", t: "Internet" }]));
  await row("sign", "Port ochdingiz, lekin bot baribir topmayapti · routerning WAN IP <b>192.168…</b>",
    "To'rtinchi muammo. Portni ochdingiz, hammasi to'g'ri, lekin bot baribir topmayapti. Routerdagi WAN ay-pi bir yuz to'qson ikki, nuqta, bir yuz oltmish sakkiz bilan boshlanadi.",
    "Muammo: ikkita router");
  await row("why", "Do'konda <b>ikkita quti</b>: provayder modemi va uning orqasida Wi-Fi router",
    "Sabab: do'konda ikkita quti bor. Provayderning modemi va uning orqasida yana bitta vay-fay router. Video ikkita eshikdan o'tishi kerak, siz faqat bittasini ochgansiz.");
  await row("fix", "<b>1-yo'l.</b> Portni <b>ikkala</b> qurilmada oching: modemda → Wi-Fi routerga, routerda → registratorga",
    "Birinchi yo'l. Portni ikkala qutida ochasiz. Modemda sakkiz ming besh yuz ellik to'rtni vay-fay routerga yo'naltirasiz. Vay-fay routerda esa registratorga, xuddi oldingidek.");
  await row("fix", "<b>2-yo'l.</b> Registratorni to'g'ridan-to'g'ri <b>modemga</b> kabel bilan ulang",
    "Ikkinchi yo'l, osonroq: registratorni to'g'ridan-to'g'ri provayder modemiga kabel bilan ulang. Shunda faqat modemda port ochasiz.");
  await row("fix", "<b>3-yo'l.</b> Provayderdan modemni <b>«bridge»</b> rejimiga o'tkazishni so'rang",
    "Uchinchi yo'l: provayderdan modemni «brij» rejimiga o'tkazishni so'rang. Bu ishni provayderning o'zi qiladi.");

  // 5 ------------------------------------------------------------ registrator password
  chapter(5, "Registrator paroli yo'q");
  sheet("5. Registrator login/paroli esda yo'q");
  await row("sign", "Egasi va xodimlar registrator parolini bilmaydi",
    "Beshinchi muammo, eng ko'p uchraydigani: registratorning parolini hech kim bilmaydi. Tartib bilan, osonidan qiyiniga boramiz.",
    "Muammo: registrator paroli yo'q");
  await row("fix", "<b>1-yo'l.</b> Kamerani o'rnatgan <b>ustaga</b> qo'ng'iroq qiling",
    "Birinchi yo'l: kamerani o'rnatgan ustaga qo'ng'iroq qiling. Ko'pincha usta parolni biladi yoki yozib qo'ygan.");
  await row("fix", "<b>2-yo'l.</b> Registrator qutisi, chek, shartnoma, registratorning ostidagi yozuvlarni qarang",
    "Ikkinchi yo'l: registratorning qutisini, chekni yoki shartnomani qarang. Ba'zan usta parolni registratorning ostiga yopishtirib qo'ygan bo'ladi.");
  await row("fix", "<b>3-yo'l.</b> Monitorda menyu ochiq bo'lsa — <b>yangi foydalanuvchi</b> oching (faqat jonli ko'rish)",
    "Uchinchi yo'l: registratorga monitor ulangan va menyu ochiq bo'lsa, sozlamalarga kirib, Camera AI uchun yangi foydalanuvchi oching. Unga faqat jonli ko'rish huquqini bering.");
  board(`<div class="sh"><h2>Yangi foydalanuvchi (namuna)</h2>${nvr("Sozlamalar → Foydalanuvchilar", `
    <div class="it">admin — Administrator</div><div class="it sel">➕ Qo'shish</div>
    <div class="inp2"><span>Foydalanuvchi</span><b>cameraai</b></div>
    <div class="inp2"><span>Parol</span><b>••••••••••</b></div>
    <div class="inp2"><span>Huquq</span><b>Operator / User</b></div>
    <div class="inp2"><span>Jonli ko'rish (Live View)</span><b>☑</b></div>
    <div class="inp2"><span>Sozlamalar, o'chirish</span><b>☐</b></div>`)}</div>`);
  await say("Mana shunday ko'rinadi. «Foydalanuvchilar» bo'limida «Qo'shish» tugmasini bosasiz. Nom va murakkab parol yozasiz. Huquqlardan faqat «Jonli ko'rish» belgilanadi. Bu eng xavfsiz yo'l: egasining asosiy paroli hech kimga berilmaydi.",
    "Faqat <b>«Jonli ko'rish»</b> huquqi — eng xavfsiz yo'l");
  await say("Diqqat: ba'zi registratorlar yangi foydalanuvchi qo'shishda admin parolini so'raydi. Unda keyingi yo'lga o'tamiz.",
    "Admin parolini so'rasa → keyingi yo'l");
  sheet("5. Registrator paroli — davomi");
  await row("fix", "<b>4-yo'l.</b> Eski qurilmalarda zavod paroli: <b>12345</b>, <b>admin</b> yoki bo'sh",
    "To'rtinchi yo'l: eski registratorlarda zavod paroli bo'lishi mumkin. Masalan, bir-ikki-uch-to'rt-besh, yoki «admin», yoki umuman bo'sh. Yangi registratorlarda zavod paroli yo'q.");
  await row("warn", "Ko'p taxmin qilmang: <b>5–7 marta</b> xato kiritilsa registrator kirishni bloklaydi",
    "Diqqat! Ko'p taxmin qilmang. Besh-yetti marta noto'g'ri kiritsangiz, registrator kirishni yarim soatga bloklab qo'yadi.");
  await row("fix", "<b>5-yo'l.</b> Kirish oynasida <b>«Parolni unutdingizmi?»</b> → QR kod → egasining ilovasi",
    "Beshinchi yo'l: registrator ekranidagi kirish oynasida «Parolni unutdingizmi?» tugmasi bor. Uni bossangiz, ekranda kyu-ar kod chiqadi.");
  board(`<div class="sh"><h2>«Parolni unutdingizmi?» (namuna)</h2>${nvr("Kirish", `
    <div class="inp2"><span>Foydalanuvchi</span><b>admin</b></div><div class="inp2"><span>Parol</span><b>?</b></div>
    <div class="it sel" style="text-align:center">Parolni unutdingizmi?</div><div class="qr"></div>
    <div style="text-align:center;font-size:13px">Ilovada skanerlang → tiklash kodi</div>`)}
    <div class="rw tip" style="margin-top:10px"><span class="k">📱</span><span>Hikvision → <b>Hik-Connect</b> · Dahua/Imou → <b>DMSS</b> yoki email · XMEye → <b>XMEye</b> ilovasi</span></div></div>`);
  await say("Kyu-ar kodni egasining telefonidagi kamera ilovasi bilan skanerlaysiz. Hikvisionda — Hik-Connect, Dahuada — di-em-es-es ilovasi yoki email, arzon registratorlarda — iks-em-ay ilovasi. Ilova tiklash kodini beradi va yangi parol qo'yasiz.",
    "QR → egasining ilovasi → tiklash kodi → yangi parol");
  sheet("5. Registrator paroli — oxiri");
  await row("fix", "<b>6-yo'l.</b> Markaning <b>rasmiy servisi</b> yoki registrator sotib olingan do'kon",
    "Oltinchi yo'l: registrator sotib olingan do'konga yoki markaning rasmiy servisiga murojaat qilish. Ular parolni tiklab berishadi.");
  await row("stop", "<b>Factory reset qilmang!</b> Hamma sozlamalar o'chishi mumkin. Har qadam — faqat egasining roziligi bilan",
    "Va yana bir bor: registratorni zavod sozlamalariga qaytarmang. Kameralar sozlamalari o'chib ketishi mumkin. Va har bir qadamni faqat egasining roziligi bilan qiling, chunki bu uning qurilmasi.");

  // 6 ------------------------------------------------------------ registrator's own IP
  chapter(6, "Registratorning IP manzili");
  board(`<div class="sh"><h2>6. Registratorning ichki IP manzili</h2>${nvr("Sozlamalar → Tarmoq (Network)", `
    <div class="inp2"><span>DHCP (avtomatik)</span><b class="hl">☐ o'chiring</b></div>
    <div class="inp2"><span>IPv4 manzil</span><b>192.168.1.64</b></div>
    <div class="inp2"><span>Maska</span><b>255.255.255.0</b></div>
    <div class="inp2"><span>Shlyuz (router)</span><b>192.168.1.1</b></div>
    <div class="inp2"><span>RTSP port</span><b>554</b></div>`)}<div class="rows" id="rows" style="margin-top:10px"></div></div>`);
  await row("sign", "Port ochish uchun registratorning <b>ichki IP</b> manzili kerak",
    "Oltinchi muammo: port ochish uchun registratorning ichki ay-pi manzili kerak. Uni qayerdan topasiz?", "Registratorning IP manzili qayerda?");
  await row("fix", "Registrator menyusi → <b>Tarmoq</b>: IPv4 manzil va RTSP port shu yerda",
    "Registrator menyusida «Tarmoq» yoki «Network» bo'limiga kiring. U yerda ay-pi manzil va ar-ti-es-pi port yozilgan. Ikkalasini ham qog'ozga yozing.");
  await row("warn", "<b>DHCP</b> yoqiq bo'lsa, svet o'chib-yonganda IP o'zgaradi va port boshqa joyga qarab qoladi",
    "Muhim: agar «DHCP» yoqilgan bo'lsa, svet o'chib yonganda registratorning manzili o'zgarib qolishi mumkin. Unda ochilgan port bo'sh joyga qarab qoladi va kamera oflayn bo'ladi.");
  await row("fix", "DHCP ni o'chiring, hozirgi IP ni qo'lda qoldiring → saqlang",
    "Yechim: DHCP ni o'chiring va hozirgi manzilni qo'lda qoldiring. Shunda manzil hech qachon o'zgarmaydi.");

  // 7 ------------------------------------------------------------ RTSP / ONVIF off, brands
  chapter(7, "Har xil markalar");
  board(`<div class="sh"><h2>7. RTSP / ONVIF o'chiq · har xil markalar</h2>${nvr("Tarmoq → Kengaytirilgan → Protokollar", `
    <div class="inp2"><span>RTSP</span><b>☑ yoqiq</b></div>
    <div class="inp2"><span>ONVIF</span><b class="hl">☑ yoqing</b></div>
    <div class="inp2"><span>RTSP autentifikatsiya</span><b>digest/basic</b></div>`)}<div class="rows" id="rows" style="margin-top:10px"></div></div>`);
  await row("sign", "Port ochiq, parol to'g'ri, lekin bot baribir «topilmadi» deydi",
    "Yettinchi muammo. Port ochiq, parol to'g'ri, lekin bot baribir topmayapti. Ehtimol registratorda video uzatish o'chirilgan.", "Muammo: RTSP yoki ONVIF o'chiq");
  await row("tip", "Bot o'zi sinaydi: Hikvision, Dahua/Imou, Uniview, XMEye/iCSee, TVT, Reolink, TP-Link va ONVIF",
    "Yaxshi xabar: bot o'zi ko'p markalarni sinab ko'radi. Hikvision, Dahua, Imou, Uniview, arzon iks-em-ay registratorlar, Ti-vi-ti, Reolink va boshqalar. Markani bilish shart emas.");
  await row("fix", "<b>1-yo'l.</b> Menyuda <b>RTSP</b> va <b>ONVIF</b> ni yoqing (Tarmoq → Kengaytirilgan yoki Protokollar)",
    "Birinchi yo'l: registrator menyusida «Tarmoq», keyin «Kengaytirilgan» yoki «Protokollar» bo'limini toping. Ar-ti-es-pi va «Onvif» ni yoqing. Ba'zi registratorlarda Onvif uchun alohida foydalanuvchi ochish kerak bo'ladi.");
  await row("fix", "<b>2-yo'l.</b> RTSP port 554 emas bo'lishi mumkin — menyudan aniq portni ko'ring va routerda o'shani oching",
    "Ikkinchi yo'l: registratorning ar-ti-es-pi porti besh yuz ellik to'rt emas, boshqa raqam bo'lishi mumkin. Menyudan aniq portni ko'ring va routerda ichki port sifatida o'shani yozing.");
  await row("stop", "Hech biri bo'lmasa — registrator modelini rasmga oling va sotuvchiga yuboring",
    "Hech biri bo'lmasa: registratorning modeli yozilgan yorlig'ini va menyusini rasmga olib, sotuvchiga yuboring. Biz modelni tekshirib, yo'lini topamiz.");

  // 8 ------------------------------------------------------------ cameras without registrator
  chapter(8, "Registratorsiz Wi-Fi kamera");
  sheet("8. Registrator yo'q — faqat Wi-Fi kameralar");
  await row("sign", "Do'konda registrator yo'q, kameralar Wi-Fi orqali to'g'ridan-to'g'ri telefonga ulangan",
    "Sakkizinchi muammo: do'konda registrator yo'q. Kameralar vay-fay orqali to'g'ridan-to'g'ri egasining telefoniga ulangan.", "Registratorsiz Wi-Fi kameralar");
  await row("fix", "<b>Imou</b>, <b>EZVIZ</b>, <b>TP-Link Tapo</b>, <b>Reolink</b>: ilovada RTSP/ONVIF yoqiladi → har bir kamera alohida ulanadi",
    "Ba'zi kameralar ishlaydi: Imou, EZVIZ, Ti-pi-link Tapo, Reolink. Ularning ilovasida ar-ti-es-pi yoki Onvif yoqiladi. Keyin har bir kamera botda alohida qo'shiladi, har biriga alohida port ochiladi.");
  await row("warn", "Har kamera uchun <b>alohida port</b>: 8554, 8555, 8556…",
    "Har bir kamera uchun alohida tashqi port ochiladi: sakkiz ming besh yuz ellik to'rt, sakkiz ming besh yuz ellik besh, va hokazo.");
  await row("stop", "<b>Tuya / Smart Life</b>, <b>V380</b> kabi faqat bulutli kameralar ko'pincha <b>ishlamaydi</b> — halol ayting",
    "Lekin halol aytamiz: Tuya, Smart Life, Vi-uch yuz sakson kabi faqat bulutli arzon kameralar ko'pincha ishlamaydi. Ularda ar-ti-es-pi yo'q. Bunday do'konga keyinchalik registrator yoki boshqa kamera tavsiya qilinadi.");

  // 9 ------------------------------------------------------------ provider blocks the port
  chapter(9, "Port yopiq");
  sheet("9. Provayder portni yopgan");
  await row("sign", "Hammasi to'g'ri qilingan, oq IP bor, lekin 554-port ishlamayapti",
    "To'qqizinchi muammo. Hammasi to'g'ri, oq ay-pi ham bor, lekin baribir ulanmayapti.", "Muammo: port yopiq");
  await row("fix", "<b>1-yo'l.</b> Boshqa tashqi port oling: <b>8554</b>, <b>10554</b> yoki <b>18554</b>",
    "Birinchi yo'l: ba'zi provayderlar besh yuz ellik to'rt portni yopib qo'yadi. Tashqi portni boshqa raqam qiling: sakkiz ming besh yuz ellik to'rt, yoki o'n ming besh yuz ellik to'rt. Ichki port o'zgarmaydi.");
  await row("fix", "<b>2-yo'l.</b> Provayderdan «kiruvchi ulanishlar uchun port ochiqmi?» deb so'rang",
    "Ikkinchi yo'l: provayderga qo'ng'iroq qilib so'rang: «Kiruvchi ulanishlar uchun portlar ochiqmi?»");

  // 10 ------------------------------------------------------------ black picture
  chapter(10, "Rasm qora");
  sheet("10. Bot topdi, lekin rasm qora");
  await row("sign", "«✅ Topildi», lekin kamera rasmi qora yoki kulrang",
    "O'ninchi muammo: bot «topildi» dedi, lekin kamera rasmi qop-qora.", "Muammo: rasm qora");
  await row("why", "Registratorning bu kanaliga kamera ulanmagan, yoki kamera o'chgan / kabeli uzilgan",
    "Sabab: registratorda bu raqamga kamera ulanmagan. Yoki kamera buzilgan, kabeli uzilgan.");
  await row("fix", "Registrator monitorida shu kanal ko'rinadimi? Ko'rinmasa — bu kamerani <b>qo'shmang</b>, egasiga ayting",
    "Yechim: registrator monitorida shu kamera ko'rinadimi, qarang. Ko'rinmasa, bu kamerani qo'shmang va egasiga aytib qo'ying: kamerangiz ishlamayapti.");

  // 11 ------------------------------------------------------------ slow internet
  chapter(11, "Internet sekin");
  sheet("11. Internet sekin", `<div class="fbox" style="display:block;text-align:center">
    <small>speedtest.net (namuna)</small><div style="display:flex;justify-content:space-around;margin-top:6px">
    <div><small>Download</small><b style="font-size:24px">48 Mbit/s</b></div>
    <div class="hl"><small>Upload</small><b style="font-size:24px">3.2 Mbit/s</b></div></div></div>`);
  await row("sign", "Kamera tez-tez oflayn bo'ladi, «oxirgi kadr» eski",
    "O'n birinchi muammo: kamera tez-tez oflayn bo'lib qoladi, holatda oxirgi kadr eski.", "Muammo: internet sekin");
  await row("why", "Bizga <b>Upload</b> (yuklash) tezligi muhim: har kamera uchun <b>~0.5–1 Mbit/s</b>",
    "Sabab: do'kon interneti sekin. Bizga yuklash tezligi muhim, ingliz tilida «Upload». Har bir kamera uchun taxminan yarimdan bir megabitgacha kerak.");
  await row("fix", "Do'kon Wi-Fi'ida <b>speedtest.net</b> → Upload ni ko'ring. 3 Mbit/s → ko'pi bilan ~3 kamera",
    "Tekshirish oson: do'kon vay-fayida «spidtest nuqta net» saytini oching va «Upload» raqamiga qarang. Masalan, uch megabit bo'lsa, uchtadan ko'p kamera qo'shmang.");
  await row("fix", "Kerakli kameralarni qoldiring (javon, kassa, eshik) yoki egasi tezroq tarif oladi",
    "Yechim: faqat eng kerakli kameralarni qoldiring — javon, kassa va eshik. Yoki egasi provayderdan tezroq tarif oladi.");

  // 12 ------------------------------------------------------------ power / internet outage
  chapter(12, "Svet yoki internet o'chsa");
  sheet("12. Svet yoki internet o'chadi");
  await row("sign", "Egasiga «kamera oflayn» xabari keladi",
    "O'n ikkinchi holat: svet yoki internet o'chsa, egasiga «kamera oflayn» degan xabar keladi.", "Svet yoki internet o'chsa");
  await row("tip", "Bu normal: svet qaytgach tizim <b>o'zi</b> qayta ulanadi, hech narsa qilish shart emas",
    "Bu normal holat. Svet qaytgach, tizim o'zi qayta ulanadi. Hech narsa qilish shart emas. Faqat oltinchi qismdagidek registrator manzili qo'lda qo'yilgan bo'lsin.");
  await row("fix", "Svet tez-tez o'chsa: router va registrator uchun <b>zaxira batareya (UPS)</b> tavsiya qiling",
    "Agar svet tez-tez o'chsa, egasiga router va registrator uchun zaxira batareya olishni tavsiya qiling.");

  // 13 ------------------------------------------------------------ owner worries about safety
  chapter(13, "Egasi xavotirda");
  sheet("13. Egasi: «Bu xavfsizmi?»");
  await row("sign", "Egasi port ochishdan yoki parol berishdan qo'rqadi",
    "O'n uchinchi holat: egasi xavotirda. «Port ochsam, parolimni bersam, xavfsizmi?» deydi.", "Egasi xavotirda: xavfsizmi?");
  await row("fix", "Asosiy parol emas — <b>faqat jonli ko'rish</b> huquqli alohida foydalanuvchi",
    "Javob bering: biz asosiy parolni olmaymiz. Faqat ko'rish huquqi bor alohida foydalanuvchi ochamiz. U bilan sozlamalarni o'zgartirib yoki videoni o'chirib bo'lmaydi.");
  await row("fix", "To'liq video <b>saqlanmaydi</b>, yuz tanilmaydi. Faqat shubhali holat rasmi va qisqa klip egasiga boradi",
    "Ikkinchidan: to'liq video hech qayerda saqlanmaydi va yuzlar tanilmaydi. Faqat shubhali holatning rasmi va qisqa videosi egasiga boradi.");
  await row("fix", "Registrator paroli murakkab bo'lsin — bu qo'shimcha himoya",
    "Uchinchidan: registrator paroli murakkab bo'lsin. Bu qo'shimcha himoya.");

  // 14 ------------------------------------------------------------ no alerts / false alerts
  chapter(14, "Signal muammolari");
  sheet("14. Signal kelmayapti yoki ko'p yolg'on signal");
  await row("sign", "Sinovda signal kelmadi", "O'n to'rtinchi muammo: sinovda xabar kelmadi.", "Signal kelmayapti yoki ko'p");
  await row("fix", "Zonalar <b>polda</b>mi? 4 xil zona ✅mi? Ish vaqti ichidami (<b>/ishvaqti</b>)?",
    "Uchta narsani tekshiring. Zonalar polga chizilganmi? To'rt xil zona ham yashilmi? Va hozir ish vaqti ichidami? Ish vaqtidan tashqarida tizim dam oladi.");
  await row("sign", "Yolg'on signal ko'p keladi", "Teskarisi: yolg'on xabar ko'p kelyapti.");
  await row("fix", "Kassa zonasini <b>kattaroq</b> chizing, <b>Xodim</b> zonasini qo'shing, eshik zonasi ko'chaga chiqmasin",
    "Yechim: kassa zonasini kattaroq chizing, kassir o'tiradigan joyga «Xodim» zonasini qo'shing, eshik zonasi esa ko'chaga chiqib ketmasin.");
  await row("stop", "Hal bo'lmasa — sotuvchiga yozing: u do'kon qoidasini sozlaydi",
    "Hal bo'lmasa, sotuvchiga yozing. U shu do'kon uchun qoidani sozlab beradi.");

  // roadmap -----------------------------------------------------------------
  chapter("🗺", "Yo'l xaritasi");
  board(`<div class="sh"><h2>🗺 Bot «topilmadi» desa — tartib bilan</h2>
    <div class="tl" id="m1"><span class="dot" style="background:#5b7cfa"></span><div><b>1.</b> Login/parol to'g'rimi? → yo'q bo'lsa: usta → quti → yangi foydalanuvchi → «Parolni unutdingizmi»</div></div>
    <div class="tl" id="m2"><span class="dot" style="background:#5b7cfa"></span><div><b>2.</b> Registrator routerga <b>kabel</b> bilan ulanganmi?</div></div>
    <div class="tl" id="m3"><span class="dot" style="background:#5b7cfa"></span><div><b>3.</b> WAN IP = 2ip.ru? → yo'q: provayderdan <b>oq IP</b> · 192.168… bo'lsa: <b>ikki router</b></div></div>
    <div class="tl" id="m4"><span class="dot" style="background:#5b7cfa"></span><div><b>4.</b> Port ochilganmi: <b>8554 → registrator IP : 554</b>?</div></div>
    <div class="tl" id="m5"><span class="dot" style="background:#5b7cfa"></span><div><b>5.</b> Registratorda <b>RTSP/ONVIF</b> yoqiqmi, RTSP port 554mi?</div></div>
    <div class="tl" id="m6"><span class="dot" style="background:#5b7cfa"></span><div><b>6.</b> Boshqa tashqi port: <b>10554</b></div></div>
    <div class="tl" id="m7"><span class="dot" style="background:#e0281e"></span><div><b>7.</b> Hech biri → model yorlig'i va menyuni <b>rasmga olib sotuvchiga</b> yuboring</div></div></div>`);
  await say("Oxirida hammasini bitta xaritaga yig'amiz. Bot «topilmadi» desa, shu tartibda tekshirasiz.", "Bot «topilmadi» desa — <b>shu tartibda</b>");
  for (const [id, t] of [
    ["m1", "Bir: login va parol to'g'rimi? Bo'lmasa — usta, quti, yangi foydalanuvchi yoki «Parolni unutdingizmi»."],
    ["m2", "Ikki: registrator routerga kabel bilan ulanganmi?"],
    ["m3", "Uch: WAN ay-pi saytdagi raqam bilan bir xilmi? Har xil bo'lsa — provayderdan oq ay-pi. Bir yuz to'qson ikki bilan boshlansa — ikkita router."],
    ["m4", "To'rt: port to'g'ri ochilganmi? Sakkiz ming besh yuz ellik to'rt, registrator manzili, besh yuz ellik to'rt."],
    ["m5", "Besh: registratorda ar-ti-es-pi va Onvif yoqilganmi?"],
    ["m6", "Olti: boshqa tashqi portni sinab ko'ring."],
    ["m7", "Yetti: hech biri bo'lmasa, registrator yorlig'ini va menyusini rasmga olib, sotuvchiga yuboring. Biz yordam beramiz."],
  ]) { lit(id); await say(t); }
  lit("");
  chapter("✓", "Tayyor");
  await vcard("Siz tayyorsiz! ✅", "", [
    ["Shoshilmang · reset qilmang · har qadamni egasi bilan kelishing", "Esda tuting: shoshilmang, hech narsani reset qilmang va har bir qadamni egasi bilan kelishing."],
    ["Savol bo'lsa — rasm yoki skrinshot bilan sotuvchiga yozing", "Savol bo'lsa, rasm yoki skrinshot bilan sotuvchiga yozing. Omad sizga!"],
  ]);
}
