#!/usr/bin/env bash
# Install (or update) the invite server on a Debian/Ubuntu VPS. Run as root from the unzipped kit:
#   sudo CURE_ADMIN_HOST=admin.cure-api.com ./deploy/setup_vps.sh
# Safe to run again: existing keys are never overwritten, files are replaced, the service is restarted.
# Test mode: CURE_SETUP_ROOT=/some/folder installs into that folder and skips users, chown and systemd.
set -euo pipefail

R="${CURE_SETUP_ROOT:-}"
ADMIN_HOST="${CURE_ADMIN_HOST:-admin.cure-api.com}"
KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP="$R/opt/cure-invite"; DATA="$R/var/lib/cure-invite"; CONF="$R/etc/cure-invite"
BACKUP="$R/var/backups/cure-invite"; UNITS="$R/etc/systemd/system"

if [ -z "$R" ]; then
  [ "$(id -u)" -eq 0 ] || { echo "run as root (sudo)"; exit 1; }
  command -v python3 >/dev/null || { echo "python3 is required (apt install python3)"; exit 1; }
  id cure >/dev/null 2>&1 || useradd --system --home-dir /var/lib/cure-invite --no-create-home --shell /usr/sbin/nologin cure
fi
own() { [ -n "$R" ] || chown "$@"; }

install -d -m 755 "$APP/server" "$APP/web"
install -m 644 "$KIT_DIR/server/invite_server.py" "$APP/server/"
install -m 644 "$KIT_DIR/web/index.html" "$KIT_DIR/web/app.js" "$KIT_DIR/web/style.css" "$APP/web/"
install -m 755 "$KIT_DIR/deploy/backup.sh" "$APP/backup.sh"
install -d -m 700 "$DATA" "$BACKUP"; own cure:cure "$DATA" "$BACKUP"
install -d -m 700 "$CONF"

if [ ! -f "$CONF/env" ]; then
  ( umask 077; python3 - > "$CONF/env" <<'PY'
import secrets
print("CURE_PEPPER=" + secrets.token_hex(32))
print("CURE_TOKEN_KEY=" + secrets.token_hex(32))
print("CURE_ADMIN_KEY=" + secrets.token_hex(24))
PY
  )
  chmod 600 "$CONF/env"
  echo "created $CONF/env with NEW keys (root-only). Do not change CURE_PEPPER / CURE_TOKEN_KEY during the test period."
else
  echo "kept the existing keys in $CONF/env"
fi

if [ -n "$R" ]; then
  echo "test mode: installed under $R (no users, no systemd)"; exit 0
fi

install -m 644 "$KIT_DIR/deploy/cure-invite.service" "$KIT_DIR/deploy/cure-invite-backup.service" \
               "$KIT_DIR/deploy/cure-invite-backup.timer" "$UNITS/"
sed -i "s/--admin-host [^ ]*/--admin-host ${ADMIN_HOST}/" "$UNITS/cure-invite.service"
systemctl daemon-reload
systemctl enable cure-invite.service cure-invite-backup.timer >/dev/null
systemctl restart cure-invite.service
systemctl start cure-invite-backup.timer
sleep 2
python3 -c "import urllib.request;print('health:', urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=5).read().decode())"
echo "admin hostname: ${ADMIN_HOST}"
echo "next: install cloudflared and create the tunnel (docs/deploy_vps_cloudflare.ja.md, section 4)."
echo "admin key (needed on YOUR computer to issue codes):  sudo grep CURE_ADMIN_KEY $CONF/env"
