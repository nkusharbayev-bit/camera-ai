# Sotuvchi qo'llanmasi: serverni o'rnatish va do'konlarni ulash

Bu hujjat sizga (xizmat egasiga) mo'ljallangan. Do'kon egalari faqat Telegram bot bilan ishlaydi.

---

## 1. Kerakli narsalar

| Nima | Qayerdan | Narxi |
|---|---|---|
| VPS server: Ubuntu 22.04/24.04, **4 vCPU, 8 GB RAM** | Hetzner (CPX31), DigitalOcean, Contabo yoki mahalliy provayder | ~$15–20/oy |
| Telegram bot | @BotFather → `/newbot` → tokenni saqlang | bepul |
| GitHub token (kodni serverga yuklash uchun) | GitHub → Settings → Developer settings → Fine-grained tokens → faqat `camera-ai` repo, **Contents: Read** | bepul |

Domen sotib olish shart emas. O'rnatish skripti `<server-ip>.sslip.io` bepul manzilini va HTTPS sertifikatini o'zi sozlaydi.

---

## 2. Serverga o'rnatish (taxminan 10 daqiqa)

Serverga SSH orqali kiring (Windows'da PowerShell, Mac'da Terminal):
```bash
ssh root@SERVER_IP
```

Kodni GitHub'dan yuklab oling. Parol so'ralganda GitHub tokenini kiriting:
```bash
git clone https://github.com/nkusharbayev-bit/camera-ai.git
```

O'rnatishni boshlang:
```bash
cd camera-ai && bash deploy/install.sh
```

Skript quyidagilarni qiladi:
1. Docker'ni o'rnatadi.
2. Bot tokenini so'raydi.
3. **"Botga /start yozing"** deydi. Telegram'da botingizga `/start` yozing, shunda siz admin bo'lasiz.
4. Hamma xizmatlarni HTTPS bilan ishga tushiradi va "TAYYOR" deb yozadi.

Telegram'da botga `/admin` yozing. Buyruqlar ro'yxati chiqsa, hammasi ishlayapti.

---

## 3. Yangi do'kon qo'shish

1. Botga yozing:
   ```
   /yangi Baraka market
   ```
   Bot **6 belgili kod** beradi. Do'konga sinov muddati avtomatik qo'shiladi (`TRIAL_DAYS`, standart 3 kun).
2. Kodni do'kon egasiga yuboring. U botni ochib, kodni yozadi va do'konga ulanadi (sizga xabar keladi).
3. Do'kon egasi botda **"➕ Kamera qo'shish"** → **"🔍 Avtomatik — har qanday marka"** ni bosadi va faqat registrator manzili, porti, logini va parolini kiritadi. Bot o'zi aniqlaydi: avval ONVIF standarti, keyin Hikvision, Dahua/Imou, Uniview, XMEye/iCSee, TVT, Reolink va TP-Link manzil turlari. Registratordagi hamma kameralarni topib, rasmlari bilan yuboradi; keraklisi "✅ Qo'shish" bilan tanlanadi. (Avtomatik topilmasa, qo'lda kiritish usuli ham qoladi:)
   - markani tanlaydi (Hikvision / Dahua / RTSP manzil);
   - IP, port, login, parol va kanal raqamini kiritadi;
   - bot ulanadi va kameradan rasm yuboradi;
   - **"✏️ Zonalarni chizish"** tugmasi orqali telefonda barmoq bilan zonalarni chizadi: JAVON, KASSA, CHIQISH va XODIM (kassir o'tiradigan joy).
4. Zonalar saqlangandan 10–20 soniya o'tib tahlil boshlanadi. Signallar do'kon egasining Telegram'iga rasm va video bilan keladi.

Birinchi do'konlarni **o'zingiz** ulang, chunki kamera tarmog'i sozlamalari (pastda) ko'pincha yordam talab qiladi.

### Zonalarni AI chizadi ("🪄 AI chizsin")
Zona oynasining tepasidagi **🪄 AI chizsin** tugmasi bosilsa, Claude (Anthropic) kamera rasmiga qarab javon, kassa, kassir va eshik zonalarini o'zi chizadi. Egasi tekshiradi va **Saqlash**ni bosadi; xato zonani ✕ bilan o'chirib, qo'lda chizadi. AI zonalarni o'zi saqlamaydi.
- Yoqish uchun serverdagi `.env` ga `ANTHROPIC_API_KEY` yoziladi (pastdagi buyruq). Kalit bo'lmasa, tugma ko'rinmaydi.
- Narxi: bir kamera uchun bir marta, taxminan bir necha sent. Bitta kamera uchun soatiga ko'pi bilan 5 marta (`AI_ZONES_PER_HOUR`).
- Kalitni qo'yish (kalit ekranda ko'rinmaydi):
  ```bash
  cd ~/camera-ai && read -rsp "Kalit: " K && echo "ANTHROPIC_API_KEY=$K" >> .env && unset K && docker compose up -d --force-recreate web
  ```

### Bir nechta kamerali do'kon: zonalar qanday chiziladi
Har bir kamera botda alohida qo'shiladi. Har bir kamerada **faqat shu kamerada ko'rinadigan** zonalar chiziladi. Tizim ularni do'kon bo'yicha birlashtiradi va odamni kameradan kameraga kiyim rangi orqali kuzatadi.

| Kamera | Nimani ko'radi | Nima chiziladi |
|---|---|---|
| 1 | 1-qator javonlar | JAVON |
| 2 | 2-qator javonlar | JAVON |
| 3 | Kassa | KASSA + XODIM (kassir) |
| 4 | Eshik | CHIQISH |
| 5 | Ombor / umumiy | hech narsa (tahlil qilinmaydi, server tejaladi) |

Qoidalar:
- Do'kon bo'yicha kamida bitta JAVON, KASSA, XODIM va CHIQISH bo'lishi kerak. Zona oynasining pastida va botdagi **📊 Holat** bo'limida nima yetishmayotgani ko'rinadi.
- Bir kamera javonni ham, eshikni ham ko'rsa, ikkalasi shu kamerada chiziladi.
- Bir xil kiyingan odamlar kameralar orasida adashtirilishi mumkin. Shuning uchun signalda javon va eshik rasmlari birga keladi.

### Kameraga internetdan ulanish (eng ko'p uchraydigan qiyinchilik)
Server kameraga internet orqali ulanadi. Buning uchun do'kon routerida **port ochilishi** kerak:
- Routerda: **Port Forwarding** → tashqi port (masalan `8554`) → registrator IP manzili, port `554`.
- Do'kon internetida **statik IP** bo'lishi kerak, yoki **DDNS** ishlatiladi. Hikvision'da: registrator → Network → DDNS.
- Botda IP o'rniga do'konning tashqi IP/DDNS manzilini, port o'rniga `8554` ni kiriting.
- ⚠️ **Xavfsizlik:** registratorning standart parolini albatta murakkab parolga almashtiring. Kamera uchun alohida, faqat ko'rish huquqiga ega foydalanuvchi ochish yanada yaxshi.

> **EZVIZ / Hik-Connect bulut orqali ulanish** (port ochmasdan) kodda bor, lekin haqiqiy kamerada hali sinalmagan.
> Avval `docs/0-QADAM_EZVIZ_SINOV.md` bo'yicha sinov qiling. Natija ijobiy bo'lsa, `.env` ga `EZVIZ_APP_KEY` va `EZVIZ_APP_SECRET` ni qo'shing.

---

## 4. To'lov va obuna

| Buyruq | Nima qiladi |
|---|---|
| `/uzaytir 3 1 200000` | 3-do'kon to'ladi: 1 oy, 200 000 so'm. Obuna uzayadi, egasiga xabar boradi |
| `/dokonlar` | Barcha do'konlar: muddati, kodi, nechta kamera onlayn |
| `/statistika` | Umumiy: do'konlar, signallar, 30 kunlik tushum |
| `/toxtat 3` va `/yoq 3` | Do'konni vaqtincha to'xtatish va qayta yoqish |
| `/qoida 3 min_shelf_seconds 2.5` | Bitta do'kon uchun qoidani sozlash (yolg'on signal ko'p bo'lsa) |

Muhim qoidalar (`/qoida ID kalit qiymat`):

| Kalit | Standart | Ma'nosi |
|---|---|---|
| `min_shelf_seconds` | 3 | Javon oldida shuncha soniya turgan odam "narsa olgan bo'lishi mumkin" deb hisoblanadi |
| `min_checkout_seconds` | 4 | Kassa oldida shuncha soniya turgan odam "to'lagan" deb hisoblanadi |
| `queue_aware` | 1 | Kassa zonasida bir nechta odam bo'lsa, faqat kassirga eng yaqini to'layotgan hisoblanadi. Navbatda turib chiqib ketgan odamga signal chiqadi. **XODIM zonasi chizilgan bo'lishi shart** |
| `alert_concealed_even_if_paid` | 0 | Qisman to'lash: javon oldida narsani yashirgandek harakat qilib, keyin to'lagan odamga 🟡 signal. ⚠️ Hozircha ishonchsiz: sinov videosida to'lagan 3 xaridorning uchalasiga ham signal chiqdi. Faqat sinov uchun yoqing |

**Cheklov:** faqat videodan nechta mahsulot olinganini va nechtasi to'langanini aniq bilib bo'lmaydi. Buning to'liq yechimi kassa dasturi bilan integratsiya (chek chiqdimi, chekda nechta mahsulot bor), u keyingi bosqichda qilinadi.

Avtomatik xabarlar:
- obuna tugashiga 3 kun qolganda sizga ham, egaga ham eslatma keladi;
- muddat tugaganda tahlil o'zi to'xtaydi;
- kamera 10 daqiqa tasvir bermasa, egaga xabar boradi.

---

## 5. Server sig'imi (nechta do'kon ko'taradi)

Har bir kamera tahlili CPU yeydi. Taxminiy hisob, 4 vCPU server uchun:

| Sozlama (`.env`) | Bir kamera uchun | 4 vCPU'da kamera |
|---|---|---|
| `ANALYSIS_FPS=5`, `CAMERA_IMGSZ=640` (standart, eng aniq) | ~0.5 yadro | ~8 (2–3 do'kon) |
| `ANALYSIS_FPS=3`, `CAMERA_IMGSZ=480` | ~0.2 yadro | ~18 (4–5 do'kon) |

Bu raqamlar sinov kompyuterida o'lchangan. Haqiqiy VPS'da `/dokonlar` dagi fps'ni kuzating: fps `ANALYSIS_FPS` dan ancha past bo'lsa, server yetmayapti. Bunday holda kattaroq server oling yoki sozlamani pasaytiring.

---

## 6. Kundalik ishlar

Loglarni ko'rish:
```bash
cd ~/camera-ai && docker compose logs -f --tail 100 bot worker
```

Yangilash (men yangi versiya chiqarganimda):
```bash
cd ~/camera-ai && git pull && docker compose up -d --build
```

Xizmatlar holati:
```bash
cd ~/camera-ai && docker compose ps
```

- Baza zaxirasi har kuni `data/backups/` ga avtomatik saqlanadi, oxirgi 14 kuni turadi.
- `.env` faylidagi `SECRET_KEY` ni **hech qachon o'zgartirmang va yo'qotmang**: kamera parollari shu kalit bilan shifrlangan. `.env` faylining nusxasini xavfsiz joyda saqlang.

---

## 7. Maxfiylik (do'konlarga aytish uchun)

- To'liq video hech qayerda saqlanmaydi. Server videoni xotirada tahlil qiladi.
- Faqat shubhali holatning rasmi va 12 soniyalik klipi do'kon egasiga yuboriladi, keyin serverdan o'chiriladi.
- Yuzni tanib olish ishlatilmaydi.
- Do'konga **"Videokuzatuv olib boriladi"** yozuvi osilishi kerak.
