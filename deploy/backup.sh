#!/bin/sh
# Nightly encrypted backup of the Prism database. Needs: gpg and a recipient key on the server.
# Run from cron: 0 2 * * * /opt/prism/deploy/backup.sh
set -e
OUT=/opt/prism-backups; mkdir -p "$OUT"; STAMP=$(date +%Y%m%d)
docker compose -f /opt/prism/deploy/compose.online.yaml exec -T prism sh -c 'python - <<PY
import sqlite3;s=sqlite3.connect("/data/prism.sqlite");d=sqlite3.connect("/tmp/b.sqlite");s.backup(d);d.close()
PY
cat /tmp/b.sqlite && rm /tmp/b.sqlite' | gpg --batch --yes --encrypt -r "$PRISM_BACKUP_KEY" -o "$OUT/prism-$STAMP.sqlite.gpg"
find "$OUT" -name 'prism-*.gpg' -mtime +30 -delete
