# 📷 Camera AI — do'konlar uchun o'g'irlikni aniqlash xizmati

Do'kon kameralari tahlil qilinadi. **Javondan narsa olib, kassadan o'tmay chiqib ketgan** odam aniqlansa,
do'kon egasining Telegram'iga rasm va video klip keladi. Egasi "✅ Tasdiqlash" yoki "❌ Yolg'on signal" tugmasini bosadi.
Xizmat do'konlarga oylik obuna bilan sotiladi.

> Tizim hech kimni "o'g'ri" deb hukm qilmaydi. U faqat shubhali holatni odamga ko'rsatadi.

## Tuzilishi

```
Do'kon kameralari (RTSP / EZVIZ bulut) ──▶  VPS server (CPU, GPU shart emas)
                                           ├─ worker: har do'kon = jarayon, har kamera = oqim
                                           │    ONNX pose model + ByteTrack → zonalar → qoida
                                           ├─ bot: admin (sotuvchi) + do'kon egalari
                                           ├─ web: Telegram Mini App (zonalarni telefonda chizish)
                                           ├─ caddy: HTTPS · backup: kunlik zaxira
                                           └─ SQLite: do'konlar, kameralar, to'lovlar, signallar
```

Signal qoidasi odamning do'kon bo'ylab yo'li bo'yicha ishlaydi. Bir nechta kamera bo'lsa ham, kiyim rangi orqali bitta odam deb kuzatiladi:
- **Javonda** ≥ 3 s turgan.
- **Kassada** < 4 s bo'lgan, ya'ni to'lamagan.
- **Chiqishga** kirgan yoki eshik yonida ko'zdan g'oyib bo'lgan.

Qo'shimcha qoidalar:
- Qo'lni bel yoki cho'ntak yoniga olib borish (yashirish) ko'rilsa, signal darajasi 🔴 bo'ladi.
- **Xodim** zonasidagi odamga (kassirga) signal berilmaydi.
- Chiqib ketib qaytgan odam yangi tashrif deb hisoblanadi.

## Hujjatlar
- **[docs/SOTUVCHI.md](docs/SOTUVCHI.md)** — serverni o'rnatish, do'kon qo'shish, to'lov, sig'im.
- [docs/DOKONDA_SINOV.md](docs/DOKONDA_SINOV.md) — tanish do'konda sinov rejasi.
- [docs/0-QADAM_EZVIZ_SINOV.md](docs/0-QADAM_EZVIZ_SINOV.md) — EZVIZ bulut ulanishini tekshirish.

## O'rnatish (VPS)

```bash
git clone https://github.com/nkusharbayev-bit/camera-ai.git
```
```bash
cd camera-ai && sudo bash deploy/install.sh
```

## Dasturchi uchun

```bash
python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
```
```bash
pytest
```

To'liq tizimni soxta Telegram bilan, internetsiz sinash:
```bash
python scripts/e2e_local.py --video shop.mp4 --zones zones.json --expect 2 --live
```

Bitta videoni tezkor tahlil qilish (annotatsiyalangan video chiqaradi):
```bash
python -m app.main --config config/cameras.yaml --camera cam1 --source video.mp4 --fps 10 --out natija.mp4
```

| Papka | Nima |
|---|---|
| `app/` | tahlil yadrosi: zonalar, xulq-atvor qoidasi, kuzatuv, re-ID, klip, ONNX detektor, ByteTrack |
| `server/` | xizmat: baza, bot, worker, Mini App, signal yuborish, shifrlash, zaxira |
| `deploy/` | `install.sh`, Caddy (HTTPS) |
| `models/pose.onnx` | odam va skelet modeli (YOLO11n-pose, ONNX) |
| `scripts/` | e2e sinov, soxta Telegram, EZVIZ sinovi, do'kondan video yozish |

## Litsenziyalar — sotishdan oldin
- `models/pose.onnx` (YOLO11, Ultralytics) — **AGPL-3.0**. Yopiq pullik xizmatda ishlatish uchun Ultralytics tijoriy litsenziyasi
  kerak, yoki model Apache-2.0 litsenziyali (masalan RTMO) modelga almashtiriladi. Detektor interfeysi bitta, almashtirish oson.
- `app/bytetrack/` — Roboflow supervision'dan, MIT.
