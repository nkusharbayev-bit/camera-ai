# Agentlar uchun o'quv videosi

Telefon ekrani ko'rinishidagi (1080×1920) ovozsiz video, o'zbekcha izohlar bilan, taxminan 6 daqiqa. Unda do'konni ulash ko'rsatiladi: kod olish, botga ulanish, kamera qo'shish, AI bilan zona chizish, port ochish, sinov va egaga topshirish.

- Do'kon, odamlar va signal videosi **chizilgan**. Haqiqiy video ishlatilmaydi.
- 5-bobdagi zona oynasi — haqiqiy `server/miniapp.html`. Uning API'si `record.js` ichida soxta (mock) javoblar bilan almashtirilgan.
- Bot xabarlari va tugma nomlari `server/bot.py`, `server/alerts.py` va `app/notifier.py` dan so'zma-so'z olingan. Ular o'zgarsa, `scenes.js` ni ham yangilang.

## Qayta yaratish

Rasmlar va signal klipini chizish:

```bash
python3 scripts/training_video/render_shop.py OUT/media
```

Videoni yozib olish (taxminan 8 daqiqa ketadi):

```bash
node scripts/training_video/record.js OUT
```

Natija: `OUT/camera-ai-agent-qollanma.mp4`.

Kerakli narsalar: Pillow, ffmpeg (libx264 va libvpx bilan) hamda Node Playwright.

Tez sinov uchun videoni 4 barobar tezroq yozish mumkin:

```bash
SPEED=4 node scripts/training_video/record.js OUT
```
