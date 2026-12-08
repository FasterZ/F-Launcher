# F Launcher — website + admin dashboard

A complete, running website (not a static file): a Python server that renders every page
from a content database, plus a password-protected admin dashboard at **`/fasterz`** where you
can edit, add, reorder and delete everything on the site. Sign-in only — there is no sign-up.

```
python3 server.py            # or: ./start.sh
```

| | URL |
| --- | --- |
| Public site | `/` |
| News index | `/news` |
| Single post | `/news/<slug>` |
| Download page | `/download` |
| Terms of Service | `/terms` |
| Privacy Policy | `/privacy` |
| Security | `/security` |
| Support | `/support` — support@flauncher.site |
| **Admin sign-in** | **`/fasterz/login`** — the only door into the dashboard |
| **Admin dashboard** | **`/fasterz`** — requires the account above |

No dependencies: Python 3 standard library only. No npm, no pip, no build step.

**One account, every surface.** The site is not a separate island any more: sign-in, coins, cosmetics,
owned items and F+ membership all come from the same Supabase project the launcher and the game use. The
new pages are `/fplus` (membership + crypto checkout) and `/store` (buy with F Coins), and the account page
now shows the membership card and coin balance from `account_overview()` — the single call every client makes.

---

## Deploying to Vercel

The server is a `BaseHTTPRequestHandler`, which is exactly the shape Vercel's Python runtime expects, so the
same `server.py` runs on Vercel unchanged. `api/index.py` is the entrypoint and `vercel.json` wires the routes.

```bash
./deploy.sh                  # production
./deploy.sh preview          # preview
```

**The Vercel side is already set up.** Project `flauncher-site`
(`prj_UFN0pNBzXEJ2ZRiMpbeGQRpL5iaO`, team `team_KxAPxdpJpo3SYf1RCWheTLao`) exists, the domain
`flauncher.site` is attached, and these environment variables are in place for production *and* preview:
`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SITE_SESSION_SECRET`, `SITE_ADMIN_PASSWORD`, `SITE_ADMIN_USER`.
The script therefore only pushes code; the first run asks you to `vercel login` (or set `VERCEL_TOKEN`).

**DNS** (at the registrar, which currently points at `ns01.trs-dns.*`): point the apex `flauncher.site` at
`216.198.79.1` and `64.29.17.1`, or use the CNAME Vercel shows in Project → Domains. Leave it on your own
nameservers; no NS change is needed.

**Deployment protection:** this team has Vercel Authentication enabled for deployment URLs
(`all_except_custom_domains`), so `*.vercel.app` links ask for a Vercel login while `flauncher.site` is public
once DNS lands. Turn it off in Project → Settings → Deployment Protection if you want the `.vercel.app` URL to be
public too.

**One optional variable:** `SUPABASE_SERVICE_ROLE_KEY`. Without it the site reads content with the publishable
key and writes with the signed-in admin's token (its own account `Faster_z` has `role='admin'`), which is enough
for the dashboard to save and for uploads to reach Storage. Adding the service key additionally lets it write
even when nobody is signed in with a Supabase account.

`vercel.json` does four things worth knowing about:

| Rule | Why |
| --- | --- |
| `/data/*` → 404 | `data/` holds the seed document; nothing in it may ever be fetched over HTTP |
| `/uploads/*` → 404 | uploads live in Supabase Storage in production, not next to the code |
| `/fasterz*` → `admin/*` | the dashboard's folder name stays local; its public URL is unchanged |
| everything else → `api/index.py` | one function renders every page, exactly as it does locally |

### Environment variables (set these in the Vercel project)

| Variable | Required | What it does |
| --- | --- | --- |
| `SUPABASE_SERVICE_ROLE_KEY` | **yes** | Content + uploads. Without it the site falls back to files, which a serverless host cannot write |
| `SITE_SESSION_SECRET` | **yes** | Signs the dashboard cookie. Every instance must agree, so it cannot be a file |
| `SITE_ADMIN_PASSWORD` | **yes** | The dashboard password. There is no built-in default any more |
| `SITE_ADMIN_USER` | no | Dashboard username (default `admin`) |
| `PAYMENTS_BASE_URL` | for F+ | The payments API (`/api/fplus/crypto/checkout` is appended) |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | no | Default to the F Launcher project |

Two ways into the dashboard, both deliberate: the password above, or a **Supabase account whose
`profiles.role` is `admin`**. The second is the only workable door on a host with a read-only filesystem, and it
keeps a second password file from being the weak link.

### What to expect on a serverless host

- **Content lives in Postgres** (`site_content`, one row). The dashboard's Save button writes there, so an
  edit survives a redeploy. `data/site.json` is only the first-run seed.
- **Uploads go to Storage** (bucket `site-uploads`) with a row in `site_assets`. 4.5 MB is the hard request
  limit on Vercel; the server's own cap is lower.
- **Sessions are a cookie** signed with `SITE_SESSION_SECRET`. Rotating that variable signs everyone out.
- The JSON backup/restore of a content document is in-memory on serverless (the previous document is kept per
  instance); the durable history is the `version` column that increments on every save.

---

## What "everything" means

The dashboard sidebar has 17 editors. Each one is a live form with save / add / delete /
reorder / duplicate, and every list row can be collapsed, moved up or down, or deleted.

| Editor | Controls |
| --- | --- |
| **Page layout** | Order of the home page sections, and show/hide any of them |
| **Site & header** | Site name, SEO title + description, **accent colour**, default theme, nav links, extra mobile links, header buttons |
| **Hero** | Title lines, paragraph, primary button, character artwork (upload or path), alt text, bottom strip text + links |
| **Loader strip** | Label and the loader icons (Vanilla → CurseForge) |
| **Feature tabs** | Section title, all 6 tabs (icon, label, subtitle, panel copy, checklist, chips), the launcher mock-up inside the panel, and the animated stats |
| **In game** | Copy, chips, screenshot, HUD panel rows, captions |
| **Rust core** | Badges, title, copy, buttons, fine print, side cards |
| **Small things** | The 6-up grid, each card with icon picker |
| **Servers** | Cards with name, initials, colour, players, version, description, tags, address |
| **Partners** | Eyebrow, title, link, partner card, chips, buttons |
| **News** | Posts: title, slug, category, date, cover image, excerpt, body, published / featured |
| **Changelog** | Heading pair, text, button, release entries |
| **FAQ** | Badge, title, subtitle, help card, every question + answer |
| **Final CTA** | Title, subtitle, both buttons |
| **Download page** | `/download` heading, platform builds (OS, file, size, URL, note, recommended), requirements |
| **Legal & support** | The four info pages: eyebrow, title, intro, last-updated date, the three highlight cards at the top, summary line, and any number of sections (heading + body). Support also has the email address and the contact cards |
| **Footer** | Eyebrow, word mark, link columns, socials, legal line, bottom links |

### Workflow

1. Edit a field → the header shows **Unsaved changes**.
2. **Save changes** (or ⌘/Ctrl + S) writes to `data/site.json`.
3. Reload the public site — it is rendered from that file, so the change is live.

Also on the Overview page: **Export JSON** (download a backup), **Import JSON** (restore one),
**Restore previous** (undo the last save), **Reset content** (back to the shipped defaults).

Image fields have an **Upload** button: files go to `/uploads` (PNG, JPG, WebP, GIF, SVG,
max 12 MB) and the path is written into the content automatically.

---

## How it is put together

```
server.py      HTTP server: routing, JSON API, content store, uploads
render.py      server-side HTML for /, /news, /news/<slug>, /download, 404
defaults.py    the content model and its default values
schema.py      field definitions that generate every admin form
admin/         dashboard (index.html, app.css, app.js)
static/        css, js, sprite, images, Figtree webfont
uploads/       uploaded images
data/site.json live content  (data/site.prev.json = previous save)
start.sh       convenience launcher (PORT env var supported)
```

Design source is unchanged from the first build: near-black theme, Figtree, hairline grid
lines, blue accent, tabbed showcase — with no store, no cosmetics and no premium tier,
as requested.

### API (used by the dashboard, usable by you)

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/content` | full content document |
| PUT | `/api/content` | replace it (dashboard Save) |
| GET | `/api/schema` | the field schema |
| POST | `/api/upload` | `{name, data:<base64 or data-URL>}` → `{path}` |
| POST | `/api/restore-backup` | undo last save |
| POST | `/api/reset` | restore shipped defaults |

Content is validated by merging your input into the default shape, so a bad or partial
document can never break the renderer.

---

## Sign-in (no sign-up)

The dashboard is now **protected by a single account that lives on the server**:

```
username: admin
password: flauncher
```

* **`/fasterz`** is the dashboard. It asks for a username and password first; the old
  `/admin` address no longer exists (404) and is not linked from anywhere on the site.
* **There is no sign-up.** No route creates users: `/fasterz/signup` returns 404, and every
  "Create account" / "Sign in" link was removed from the public pages. The account only
  changes from **Account & password** inside the dashboard, or from the host.
* The public site has **no sign-in button at all** — clicking around the marketing pages can
  never dump a visitor into the dashboard.
* **Sign out** is in the top-right of the dashboard (and in the sidebar, and on the Account page).
* Sessions are signed cookies, `HttpOnly` + `SameSite=Lax`, valid for 7 days. Changing the
  username invalidates sessions in other browsers.
* Passwords are stored as **PBKDF2-SHA256** (200k rounds, per-install salt) in
  `data/auth.json` — never plain text. Login attempts are throttled (8 failures / 5 min / IP).
* Every API route except `/api/health`, `/api/login`, `/api/session` returns 401 without a
  valid session, so the content API is not open either.

### Locked out?

```bash
python3 reset_admin.py                  # back to admin / flauncher
python3 reset_admin.py myuser mypassword  # or set your own (8+ chars)
```

Changing the password from the dashboard rewrites `data/auth.json` and keeps you signed in.
The dashboard shows a red warning while the default password is still in use.

### Confirmed behaviour

| Check | Result |
| --- | --- |
| `/fasterz/` while signed out | `302 → /fasterz/login` |
| `/fasterz/app.js` while signed out | `302 → /fasterz/login` |
| `/fasterz/signup` | `404` once signed in — no such page exists |
| `GET/PUT /api/content` while signed out | `401` |
| Wrong password | `401`, throttled after 8 tries |
| Correct password | session cookie, dashboard + API reachable |
| Sign out | cookie cleared, `/fasterz/` redirects again |
| `/admin`, `/admin/login`, `/login` | `404` — the dashboard moved |
| Password change | old password rejected, new one accepted |

The public site (`/`, `/news`, `/news/<slug>`, `/download`) stays fully open — only the
dashboard and its API need a session.

---

## SEO

The site is built to be indexable and machine-readable out of the box, with every URL pointing at
**https://www.flauncher.site**. The base address is one field — *Site & header → SEO & metadata →
Canonical site URL* — and canonical tags, Open Graph, Twitter cards, JSON-LD and the sitemap all
follow it.

**On every page**

| Tag | What it does |
| --- | --- |
| `<title>` | Unique per page, keyword-first, kept under ~60 characters |
| `meta description` | Unique, 130–160 characters, written per page |
| `link rel=canonical` | Absolute, self-referencing (`/terms/` and `/terms` both resolve to one URL) |
| `meta robots` | `index, follow, max-image-preview:large, max-snippet:-1` — `noindex` on 404s only |
| `hreflang` | `en` + `x-default` |
| Open Graph | `og:type`, `og:site_name`, `og:title`, `og:description`, `og:url`, `og:image` (1200×630), image dimensions and alt |
| Twitter/X | `summary_large_image` card with image alt |
| `theme-color` | Dark and light variants for mobile browser chrome |
| RSS | `<link rel=alternate>` to `/rss.xml` |
| Structured data | JSON-LD `@graph`, see below |

**Structured data (JSON-LD)**

- `Organization` — name, URL, logo, support email, contact point, social profiles (`sameAs`)
- `WebSite` — site name, description, language, publisher
- `SoftwareApplication` — `GameApplication`, free `Offer` (price 0 USD), OS list, version and release date pulled from the changelog, download URL
- `FAQPage` — built from the FAQ section, eligible for FAQ rich results
- `BlogPosting` — on `/news/<slug>`, with headline, dates, image, author and publisher
- `WebPage` + `BreadcrumbList` — on every inner page

**Crawl files**

| File | Contents |
| --- | --- |
| `/robots.txt` | Allows everything except `/fasterz`, `/api/`; points at the sitemap |
| `/sitemap.xml` | Home, download, news, the three legal pages, support, and every published post — with `lastmod`, `changefreq` and priority |
| `/rss.xml` | The 20 newest posts (`/feed.xml` works too) |

**Assets**

`static/img/og.png` is a real 1200×630 social card rendered in the site's own typeface; it is the
`og:image`, the Twitter image and the Organization logo. Hero images use `fetchpriority="high"`,
everything below the fold uses `loading="lazy" decoding="async"`, and the web font is preloaded.

**Before you launch**

1. Point `www.flauncher.site` at the server and serve it over HTTPS (the canonical URL is https).
2. Add the property in Google Search Console, paste the verification code into *Google Search Console
   verification code*, then submit `https://www.flauncher.site/sitemap.xml`.
3. Do the same in Bing Webmaster Tools. Both accept the sitemap and RSS feed directly.
4. Redirect the bare domain `flauncher.site` to `www.flauncher.site` so only one hostname is indexed.

Honest note: none of this guarantees a number-one ranking. It guarantees that nothing technical is
holding the site back — unique titles, clean canonicals, valid structured data, a sitemap, fast pages
and a well-linked page hierarchy. Ranking above established launchers then comes down to content and
links: publishing real release notes, guides built around what players search for ("how to install
Fabric mods", "best Minecraft launcher 2026"), and getting listed in directories like Modrinth,
CurseForge and launcher round-ups.


### Audit fixes (verified)

A full pass over routes, APIs, the dashboard and the browser found and fixed:

1. **Write requests could kill the connection.** `do_POST`/`do_PUT`/`do_DELETE` had no exception
   guard, so a malformed JSON body raised `JSONDecodeError`, the handler died and the client got a
   dropped connection instead of an answer. All write verbs are now wrapped, and body parsing raises
   a clean `BadRequest` → `400 {"error": "Invalid JSON body"}`.
2. **Oversized bodies** are rejected with `413` instead of an unhandled `ValueError`; the body is
   drained first so the client can read the response.
3. **Wrong current password on `/api/account`** returned `400`; it is now `403`. (`401` would make
   the dashboard treat a typo as "session expired" and sign you out.)
4. **SVG uploads are refused** — an uploaded `.svg` could carry script and run on your own origin.
   Uploads are re-saved as PNG and served with `Content-Security-Policy: default-src 'none'; sandbox`.
5. **Security headers added** to every response: `Referrer-Policy`, `Permissions-Policy`,
   `Cross-Origin-Opener-Policy`, plus `X-Robots-Tag: noindex, nofollow` on `/fasterz` and `/api/`.
6. **`OPTIONS`** returned `501`; it now answers `204` with an `Allow` header.
7. **Lint:** unused imports and shadowed variables removed — `pyflakes` and `node --check` both clean.

Verified afterwards: 40 concurrent page loads all `200`, all 17 editors render, add/duplicate/delete/
reorder on list items, save round-trip reflected publicly, reset + restore-backup, export JSON,
tabs, FAQ, mobile menu, theme toggle, copy-to-clipboard, image `alt` coverage, single `h1` per page,
no horizontal overflow at 390 px (public and dashboard), zero JavaScript errors, no third-party requests.

---

## Notes

* The info pages are written for trust, not compliance theatre: three "short version" cards at the
  top of each page, the same rules in short sentences, promises made in the first person, a
  cross-link row and a "not sure about something? email us" band at the bottom. The only
  no-warranty / no-affiliation wording left is the small print that a free product genuinely
  needs, and it is phrased plainly ("the honest bit about software").
* The info pages live in `content_pages.py` (plain text, rendered to paragraphs and bullets) and
  are edited from **Legal & support** in the dashboard. The whole site's footer, the bottom bar
  and the nav all link to them.
* Dashboard URL is `/fasterz` (the code and files still live in the `admin/` folder on disk;
  only the public address changed, via `DASH` at the top of `server.py` — change that one
  line to move it again).
* The early-access announcement bar was removed — from the page, from the content model and
  from the Site & header editor. There is no "Apply" strip anywhere now.
* Demo content: the server list, changelog entries, dates and partner programme are
  placeholder copy. Server names/addresses of public Minecraft servers are real.
* Buttons point at in-page anchors or `/download` until you wire real URLs.
* The mascot and landscape are AI-generated placeholder art (`assets/` holds the originals);
  replace them in the Hero / In game editors whenever you like.
