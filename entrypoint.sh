#!/usr/bin/env sh
set -eu

# Demo kalici kayit tutmaz: veritabani konteynerin gecici diskinde durur ve
# her yeniden baslatmada sifirdan olusturulur.
DB_PATH="${DB_PATH:-/data/demo.db}"
export DB_PATH
mkdir -p "$(dirname "$DB_PATH")"

echo "==> Migrasyonlar uygulaniyor"
python manage.py migrate --noinput

echo "==> SQLite WAL modu ayarlaniyor (es zamanli okumalar icin)"
python - <<'PY'
import os
import sqlite3

con = sqlite3.connect(os.environ['DB_PATH'])
print('    journal_mode =', con.execute('PRAGMA journal_mode=WAL').fetchone()[0])
con.close()
PY

echo "==> Gunicorn baslatiliyor"
exec gunicorn config.wsgi:application \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-2}" \
    --threads "${WEB_THREADS:-4}" \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
