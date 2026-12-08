# Deploying this repo through Git

Everything on the Vercel side already exists, so this is a connect-and-push, not a setup.

| Thing | Value |
| --- | --- |
| Vercel project | `flauncher-site` — `prj_UFN0pNBzXEJ2ZRiMpbeGQRpL5iaO` |
| Team | `team_KxAPxdpJpo3SYf1RCWheTLao` |
| Domain already attached | `flauncher.site` (waiting on DNS) |
| Env vars already set (production + preview) | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SITE_SESSION_SECRET`, `SITE_ADMIN_PASSWORD`, `SITE_ADMIN_USER` |
| Supabase project | `hdykkapxsbtbcogkvzaf` — migrations 0014, 0015 and 0016 are applied |

## 1. Push the code

The files in this archive **are** the repo root (no nested folder), so Vercel needs no Root Directory setting.

```bash
mkdir flauncher-site && cd flauncher-site
unzip -o ~/Downloads/flauncher-site-git.zip -d .
git init -b main
git add -A
git commit -m "F Launcher site: unified account, F+ and store"
git remote add origin git@github.com:<you>/flauncher-site.git     # create the repo empty, no README
git push -u origin main
```

Nothing secret is committed: `data/auth.json`, `uploads/`, `__pycache__/` and the generated
`inline_assets.py` are all in `.gitignore` and are absent from this archive.

## 2. Connect the repo to the existing project

Vercel dashboard → **flauncher-site** → **Settings → Git** → *Connect Git Repository* → pick the repo →
Production Branch `main`.

Leave the framework preset on **Other** and the build/install commands empty: `vercel.json` already declares the
build (`@vercel/python` on `api/index.py`) and the routing, and there is nothing to install — the site is Python
standard library only.

The first push after connecting builds and publishes to production. Every later push to `main` redeploys.

> If the repo lives under a personal account and not the `FasterZ` team, that is fine — the project stays in the
> team; only the repo link is personal.

## 3. DNS for flauncher.site

The domain is attached to the project but your registrar still points at `ns01.trs-dns.*`. Add:

| Type | Name | Value |
| --- | --- | --- |
| A | `@` | `216.198.79.1` |
| A | `@` | `64.29.17.1` |
| CNAME | `www` | `cname.vercel-dns.com` |

(Vercel shows the same values under Project → Domains → `flauncher.site`.) Leave the nameservers alone.

Once DNS resolves, `https://flauncher.site` is the live site and the certificate issues automatically.

## 4. What to check after the first deploy

1. `https://<deployment>.vercel.app/` — or the custom domain — renders the home page. Deployment URLs on this
   team require a Vercel login (`all_except_custom_domains`); the custom domain does not.
2. `/fplus` and `/store` render. Prices show even with no payment host configured; the buy button refuses
   politely rather than pretending to charge.
3. `/fasterz` → sign in with username `admin` and the password in the Vercel env var `SITE_ADMIN_PASSWORD`.
   Edit something, **Save**. The first save is what creates the `site_content` row; from then on the site reads
   its content from Postgres instead of `data/site.json`.
4. Upload an image in the dashboard → it lands in Storage bucket `site-uploads` and the URL starts with
   `https://hdykkapxsbtbcogkvzaf.supabase.co/storage/v1/object/public/site-uploads/`.

The dashboard writes as an **admin**: either the signed-in Supabase account whose `profiles.role` is `admin`
(your account `Faster_z` already is), or the service role if you add `SUPABASE_SERVICE_ROLE_KEY` to the project.
Without either, Save returns an explicit error instead of reporting success.

## 5. Known gaps, so they are not surprises

- **Payments**: `PAYMENTS_BASE_URL` is unset because the payments API (`server/api` in the launcher repo) has no
  successful deployment yet. Until it is deployed and that variable points at it, F+ checkout cannot open an
  invoice.
- **Launcher F+ UI**: the launcher-side wiring (membership badge, `Use with F+`) is committed in the launcher
  repo's source but needs a new installer build before users see it.
- **In-game jar**: `FLauncher-v4.0.jar` reads `config/f-launcher.json` written by the launcher; it has no
  membership check of its own and cannot get one without a rebuild. The launcher decides what reaches that file.
