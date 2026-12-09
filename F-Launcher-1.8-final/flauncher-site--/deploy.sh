#!/usr/bin/env bash
# Deploy the F Launcher site to Vercel.
#
# Everything the deployment needs already exists on the Vercel side:
#   project   flauncher-site        (prj_UFN0pNBzXEJ2ZRiMpbeGQRpL5iaO, team team_KxAPxdpJpo3SYf1RCWheTLao)
#   domain    flauncher.site        (attached; waiting on DNS at your registrar)
#   env       SUPABASE_URL, SUPABASE_ANON_KEY, SITE_SESSION_SECRET, SITE_ADMIN_PASSWORD, SITE_ADMIN_USER
#
# So this script only has to push the code. The first run asks you to log in (`vercel login`); after that it is
# non-interactive.
#
#   ./deploy.sh              → production deploy
#   ./deploy.sh preview      → preview deploy instead
#   VERCEL_TOKEN=… ./deploy.sh   → no login prompt (token from vercel.com/account/tokens)
set -euo pipefail

TARGET="${1:-production}"
PROJECT="flauncher-site"
SCOPE="team_KxAPxdpJpo3SYf1RCWheTLao"
HERE="$(cd "$(dirname "$0")" && pwd)"

cd "$HERE"
[ -f server.py ] || { echo "Run this from the site folder (server.py not found)."; exit 1; }

command -v node >/dev/null || { echo "Node is required once, to run the Vercel CLI via npx."; exit 1; }

ARGS=(deploy --yes --scope "$SCOPE" --project "$PROJECT")
[ "$TARGET" = "production" ] && ARGS+=(--prod)

echo "Deploying $PROJECT ($TARGET)…"
npx --yes vercel@latest "${ARGS[@]}"

echo
echo "Done. The site is live on the deployment URL printed above, and on flauncher.site once DNS resolves."
