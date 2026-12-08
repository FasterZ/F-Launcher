# Security review — F Launcher website, launcher and database

Reviewed for publication. Every item below was found in this codebase, not imagined: each has the file or SQL
object where it lives, what an attacker could have done, and what changed. Anything still open is in the last
section with the reason it is not closed yet.

Date: 26 November 2026.

---

## 1. Fixed — the website pointed at a Supabase project that does not exist

`fl_store.py` and the CSP in `server.py` used `hdykkapaxsbtbcogkvzaf`; the real project is
`hdykkapxsbtbcogkvzaf` (transposed `a`/`s`). `supabase_auth.py` had it right, so sign-in worked while the new
store and F+ code would have failed every call with a DNS/404 error — and the CSP would have permitted a host
that does not exist.

Fixed in both files, and the same typo was corrected in `f-launcher/docs/FPLUS-CRYPTO.md` (two places) so the
wrong ref does not come back from documentation.

## 2. Fixed — the dashboard shipped with a known admin password

`data/auth.json` was committed with `isDefault: true`: username `admin`, PBKDF2 hash of `flauncher`, plus a
fixed cookie-signing secret. Anyone who read the repository — or fetched `/data/auth.json` from a deployment —
could sign into `/fasterz` and edit the published site.

- The file is deleted, listed in `.gitignore` **and** `.vercelignore`, and `/data/*` is a 404 route in
  `vercel.json` so it cannot be served even if it reappears.
- `load_auth()` no longer falls back to a default password: `SITE_ADMIN_PASSWORD` wins, otherwise a random
  password is generated and printed to stderr once.
- `SITE_SESSION_SECRET` makes the cookie secret an environment value, because a per-instance file would mean a
  different secret on every serverless instance.

## 3. Fixed — `wallet_reconcile()` was a coin mint

Migration `0009` exposed `wallet_reconcile(p_coins)` to any signed-in client and trusted `p_coins` up to
1,000,000. Any player could open the console — no launcher, no wallet file, no payment — and set their balance
to the ceiling. Coins buy the cosmetic catalogue, so this made the store free and undercut F+.

Migration **0015** replaces it with a one-time adoption: the `wallet_adopted` flag is spent on the first call,
the raise is capped at 5,000 coins, and every adoption writes an `audit_log` row (`wallet.adopt`) so an inflated
balance is visible after the fact. `adopt_local_balance()` — the same operation under an older name — now uses
the same ceiling and the same flag, so neither one is the softer door. Verified live: the cap reads `5000` from
the deployed function body.

## 4. Fixed — `anon` could execute every function that needs a user

This project's default privileges grant `EXECUTE` to `anon` on every newly created function. 21 functions —
`store_buy`, `store_state`, `claim_daily`, `account_overview`, `claim_cosmetic`, the friend functions and the
rest — were callable without a session. None was exploitable: each returns `UNAUTHORIZED` before touching a row
because `auth.uid()` is null. But that single `if` was the only thing in the way, and one future edit that
forgets it becomes a live hole.

Migration **0015** revokes `EXECUTE` from `anon` on all 21, and re-grants the signed-in ones to `authenticated`.
Verified live: `anon` → false, `authenticated` → true for `account_overview`, `store_buy`, `store_state`,
`wallet_reconcile`, `claim_daily`. `register_profile` and `check_username_available` stay callable during
sign-up, which is the only place a session does not exist yet.

## 5. Fixed — the admin gate swallowed the player endpoints

Both the read and write routers returned `401 Not signed in` for **any** path under `/api/` without a dashboard
session. The store, checkout and account-summary endpoints added for the website therefore never ran — the
store's buy button received the dashboard's sign-in redirect instead of an answer.

A short allowlist (`PUBLIC_API`) now names the three player-facing endpoints; everything else under `/api/`
still needs an admin session. Verified with `curl`: the three return their own JSON 401 with the correct
sign-in link, while `/api/content` still returns the dashboard's.

## 6. Fixed — failed requests poisoned keep-alive connections

Any early return (401, 403, redirect) left a POST body unread in the socket. On a persistent connection the next
parse read that JSON as a request line and the server logged `Bad request syntax` / `501 Unsupported method`.
The second request on a connection after an error was therefore answered wrongly.

`drain_body()` reads and discards an unread body before any response, and `handle_one_request()` resets that
bookkeeping per request (one handler instance serves a whole keep-alive connection). Verified: five mixed
requests down one socket now return 401, 401, 200, 401, 200 with zero parse errors.

## 7. Fixed — content edits were silently lost on a serverless host

`save_content()` wrote `data/site.json` next to the code. On Vercel that filesystem is read-only (and thrown
away between requests), so the dashboard could report success and lose the edit, and a redeploy would overwrite
whatever survived.

Content now lives in `public.site_content` (one row, `version` incremented by trigger) and is written with the
service role. `save_content()` raises when the database write fails instead of falling back to a file, so the
dashboard cannot claim a save that did not happen. `data/site.json` is only the seed.

## 8. Fixed — uploads had nowhere to go

`/api/upload` wrote into `uploads/` beside the code, which does not exist after a deployment. It now goes to the
`site-uploads` Storage bucket with a metadata row in `site_assets`; the bucket is public-read (logos and
screenshots on a public site) and has **no** insert/update/delete policy for `anon` or `authenticated`, so the
bytes can only arrive through the site server, which holds the service role.

## 9. Added — response hardening

Every response now carries `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Referrer-Policy`,
`X-Content-Type-Options`, `Permissions-Policy` and `Cross-Origin-Opener-Policy`. HTML pages add a
Content-Security-Policy pinned to `'self'` for scripts, styles, fonts and forms, `frame-ancestors 'none'`, and
`connect-src` limited to this origin plus the Supabase project — so an injected script cannot phone home even
if one ever gets in.

`style-src` and `script-src` still allow `'unsafe-inline'`, because these pages carry their own CSS variables
and small event handlers. Removing that needs nonce-based templates; it is the strongest remaining hardening
step and it is a refactor, not a one-line change.

## 10. Verified — what the database will not let a client do

- `profiles.coins` / `profiles.role` are protected by the `protect_privileged_columns` trigger; a signed-in
  user cannot raise their own balance or make themselves an admin by updating their profile row.
- `entitlements` and `purchases` accept no client writes at all; F+ is granted only by `grant_fplus()`, which is
  service-role only and extends from `greatest(now(), expires_at)` so a renewal cannot shorten a membership.
- `store_buy()` is atomic and derives the buyer from `auth.uid()`; it re-reads the price from `store_catalogue`,
  so a tampered client cannot propose a price.
- `site_content` has a select policy for everyone and **no** write policy, so RLS denies every client write.
- `claim_daily()` computes the ladder server-side and refuses a second claim on the same date.

---

## Still open, with reasons

1. **The in-game client does not check F+.** `FLauncher-v4.0.jar` is compiled and reads its own
   `config/f-launcher.json`; it has no membership check and cannot get one without a rebuild. What the launcher
   can do — and now does — is decide *what* reaches that file: the Cosmetics tab equips a licensed item into the
   local locker, which the main process writes into the game config. A player who edits that config by hand can
   show an unowned cosmetic on their own screen. That is a client-side cosmetic, not an entitlement the server
   honours, and the code says so where the rule lives (`src/shared/fplus.ts`).
2. **`'unsafe-inline'` in the CSP** (item 9) — needs templating with nonces.
3. **The payments API host.** `PAYMENTS_BASE_URL` must point at a deployment of `server/src` that can hold
   `NOWPAYMENTS_API_KEY` and `SUPABASE_SERVICE_ROLE_KEY`. Until it is deployed, `/fplus` shows the price list
   with the checkout button refusing politely rather than pretending to charge.
4. **Two test files cannot run in this working copy**: `test/cosmetics-catalogue.test.mjs` reads
   `resources/cosmetics/catalogue.json` and `test/cosmetics-bridge.test.mjs` bundles
   `src/shared/cosmeticsBridge.ts`; neither file exists here. Unrelated to the changes above, but they cannot be
   counted as passing either.
