#!/usr/bin/env bash
# Camera AI — Ubuntu VPS'ga bitta buyruq bilan o'rnatish.
#   cd camera-ai && sudo bash deploy/install.sh
# Qayta ishga tushirsa ham xavfsiz: mavjud .env (va SECRET_KEY) saqlanib qoladi.
set -euo pipefail
cd "$(dirname "$0")/.."

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31mXATO: %s\033[0m\n' "$*" >&2; exit 1; }

[ "$(id -u)" -eq 0 ] || die "root sifatida ishga tushiring: sudo bash deploy/install.sh"

if ! command -v docker >/dev/null 2>&1; then
  say "Docker o'rnatilmoqda"
  curl -fsSL https://get.docker.com | sh
fi
docker compose version >/dev/null 2>&1 || die "docker compose topilmadi"

set_env() {  # set_env KEY VALUE  — .env ichida qiymatni yozadi/almashtiradi
  if grep -q "^$1=" .env; then sed -i "s|^$1=.*|$1=$2|" .env; else echo "$1=$2" >> .env; fi
}
get_env() { grep "^$1=" .env 2>/dev/null | head -1 | cut -d= -f2- | sed 's/[[:space:]]*#.*//'; }

[ -f .env ] || cp .env.example .env

# 1) Bot token
TOKEN="$(get_env TELEGRAM_BOT_TOKEN)"
while [ -z "$TOKEN" ]; do
  read -rp "Telegram bot tokeni (@BotFather): " TOKEN
  curl -fs "https://api.telegram.org/bot${TOKEN}/getMe" | grep -q '"ok":true' || { echo "Token noto'g'ri"; TOKEN=""; }
done
set_env TELEGRAM_BOT_TOKEN "$TOKEN"
BOTNAME=$(curl -fs "https://api.telegram.org/bot${TOKEN}/getMe" | grep -o '"username":"[^"]*"' | cut -d'"' -f4)

# 2) Secret key (faqat birinchi marta)
[ -n "$(get_env SECRET_KEY)" ] || set_env SECRET_KEY "$(head -c 48 /dev/urandom | base64 | tr -d '/+=\n' | head -c 48)"

# 3) Domen: <ip>.sslip.io — bepul, sotib olish shart emas
if [ -z "$(get_env DOMAIN)" ]; then
  IP=$(curl -fs4 https://api.ipify.org || curl -fs4 https://ifconfig.me)
  [ -n "$IP" ] || die "Server IP manzilini aniqlab bo'lmadi"
  set_env DOMAIN "${IP//./-}.sslip.io"
fi
DOMAIN="$(get_env DOMAIN)"
set_env PUBLIC_URL "https://${DOMAIN}"

# 4) Admin chat ID — botga /start yozish orqali aniqlanadi
if [ -z "$(get_env ADMIN_CHAT_IDS)" ]; then
  say "Telegram'da @${BOTNAME} botini oching va /start yozing (60 soniya kutiladi)..."
  curl -fs "https://api.telegram.org/bot${TOKEN}/deleteWebhook" >/dev/null || true
  ADMIN=""
  for _ in $(seq 1 30); do
    ADMIN=$(curl -fs "https://api.telegram.org/bot${TOKEN}/getUpdates?timeout=2" \
            | grep -o '"chat":{"id":-\?[0-9]*' | head -1 | grep -o -- '-\?[0-9]*$' || true)
    [ -n "$ADMIN" ] && break
    sleep 2
  done
  [ -n "$ADMIN" ] || die "/start kelmadi. Qayta ishga tushiring."
  set_env ADMIN_CHAT_IDS "$ADMIN"
  echo "Admin ID: $ADMIN"
fi

# 5) Firewall
if command -v ufw >/dev/null 2>&1 && ufw status | grep -q active; then
  ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null
fi

say "Ishga tushirilmoqda (birinchi marta 3-5 daqiqa)"
mkdir -p data
docker compose up -d --build

say "Tekshirilmoqda"
for _ in $(seq 1 30); do
  curl -fsk "https://${DOMAIN}/healthz" >/dev/null 2>&1 && break
  sleep 3
done
docker compose ps
if curl -fs "https://${DOMAIN}/healthz" >/dev/null 2>&1; then
  say "TAYYOR! HTTPS ishlayapti: https://${DOMAIN}"
else
  echo "Diqqat: https://${DOMAIN} hali javob bermayapti (sertifikat olinmoqda bo'lishi mumkin). Loglar: docker compose logs caddy"
fi
cat <<EOT

Keyingi qadamlar:
  1) Telegram'da @${BOTNAME} ga /admin yozing
  2) /yangi Do'kon nomi  — birinchi do'konni yarating
Foydali buyruqlar:
  docker compose logs -f bot worker   # loglar
  git pull && docker compose up -d --build   # yangilash
EOT
