#!/usr/bin/env bash
# F Launcher — start the site + admin dashboard (Python standard library only)
cd "$(dirname "$0")"
PORT="${PORT:-8000}"
echo "→ site:  http://localhost:$PORT"
echo "→ admin: http://localhost:$PORT/admin"
exec python3 server.py "$PORT"
