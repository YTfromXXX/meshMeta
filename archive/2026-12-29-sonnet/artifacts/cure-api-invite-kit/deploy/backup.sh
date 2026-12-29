#!/usr/bin/env bash
# Consistent online backup of the SQLite database (safe while the server is running).
# Keeps the last CURE_BACKUP_KEEP_DAYS days. Files are readable by their owner only.
set -euo pipefail
DB="${CURE_DB:-/var/lib/cure-invite/invites.sqlite3}"
OUT_DIR="${CURE_BACKUP_DIR:-/var/backups/cure-invite}"
KEEP_DAYS="${CURE_BACKUP_KEEP_DAYS:-14}"

umask 077
mkdir -p "$OUT_DIR"
OUT="$OUT_DIR/invites-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"

python3 - "$DB" "$OUT" <<'PY'
import sqlite3, sys
src = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
dst = sqlite3.connect(sys.argv[2])
with dst:
    src.backup(dst)
ok = dst.execute("PRAGMA integrity_check").fetchone()[0]
dst.close(); src.close()
if ok != "ok":
    sys.exit("integrity check failed: " + ok)
PY

find "$OUT_DIR" -name 'invites-*.sqlite3' -mtime +"$KEEP_DAYS" -delete
echo "backup written: $OUT"
