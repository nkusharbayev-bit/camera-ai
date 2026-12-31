# Agentlar uchun o'quv videolari (o'zbekcha ovoz bilan)

Uchta video, telefon formatida (1080×1920), o'zbekcha ovoz va ekrandagi izohlar bilan:

| Fayl | Video | Davomiyligi |
|---|---|---|
| `video1_tayyorgarlik.js` | 1. Do'konga borishdan oldin: tizim qanday ishlaydi, egasiga 5 ta savol, nima olib borish kerak, svetofor rejasi | ~5 daq |
| `video2_ulash.js` | 2. Do'konda qadamma-qadam ulash: kod, bot, kamera, AI zonalar, port ochish, sinov, egaga topshirish | ~11 daq |
| `video3_muammolar.js` | 3. Muammolar va yechimlar: Wi-Fi yo'q, oq IP yo'q, parollar, ikki router, markalar, port, sekin internet va boshqalar, oxirida yo'l xaritasi | ~15 daq |

Ovoz:
- Microsoft Edge neyron TTS, `uz-UZ-MadinaNeural` ovozi, `edge-tts` paketi orqali. Bu norasmiy yo'l.
- Tarmoqda `speech.platform.bing.com` ochiq bo'lishi kerak.
- `voice.py` TTS'ga yuborishdan oldin `o'`/`g'` ni `oʻ`/`gʻ` ga almashtiradi, shunda talaffuz to'g'ri bo'ladi.

Boshqa narsalar:
- Do'kon, odamlar va signal videosi chizilgan. 2-videodagi zona oynasi esa haqiqiy `server/miniapp.html`, uning API'si `record.js` da soxta (mock) javoblar bilan almashtirilgan.
- Bot xabarlari va tugma nomlari `server/bot.py`, `server/alerts.py` va `app/notifier.py` dan so'zma-so'z olingan. Ular o'zgarsa, ssenariylarni ham yangilang.
- Umumiy dvigatel `engine.js` da: chat, tugmani bosish, karta, brauzer, sxema, muammo varag'i, registrator menyusi va `say()` funksiyasi.

## Qayta yaratish

Rasmlar va signal klipini chizish:

```bash
python3 scripts/training_video/render_shop.py OUT/media
```

Tez sinov yurishi. Bu ssenariydagi hamma gaplarni `OUT/voice/2-asosiy-ulash.texts.json` ga yig'adi:

```bash
SPEED=10 node scripts/training_video/record.js OUT video2_ulash.js 2-asosiy-ulash
```

Ovoz yaratish (kesh bilan: o'zgarmagan gaplar qayta yaratilmaydi):

```bash
python3 scripts/training_video/voice.py OUT/voice/2-asosiy-ulash.texts.json OUT/voice
```

Haqiqiy tezlikda yozib olish va ovozni qo'shish:

```bash
node scripts/training_video/record.js OUT video2_ulash.js 2-asosiy-ulash
```

Natija: `OUT/camera-ai-2-asosiy-ulash.mp4`.

Kerakli narsalar: Pillow, edge-tts, ffmpeg (libx264, libvpx, aac) va Node Playwright.
