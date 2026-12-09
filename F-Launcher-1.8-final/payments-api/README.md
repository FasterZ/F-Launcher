# payments-api — the F Launcher payments & F+ backend, as Vercel functions

This folder is its own Vercel project (`f-launcher-payments`), deployed from the **same** git repo as the
website. It is deliberately separate from the site so that a payments bug can never take the marketing site
down, and so the site's Python function and this Node function deploy independently.

Zero npm dependencies — the whole API is one pre-bundled file (`api/_handler.js`).

## Why one file per route

Vercel's zero-config Node runtime maps **files** to routes: `api/health.js` answers `/api/health` and nothing
else. A single `api/index.js` that dispatches on `req.url` only ever answers `/api` and `/api/index` — every
other path 404s before your code runs. So the router lives in `api/_handler.js` (the leading underscore keeps
Vercel from publishing it) and each route is a one-line wrapper that hands the request to it:

```
api/_handler.js                 <- the whole API (bundle from server/src/paymentsCore.ts + cryptoPayments.ts)
api/health.js                   -> GET  /api/health
api/fplus/tiers.js              -> GET  /api/fplus/tiers
api/fplus/status.js             -> GET  /api/fplus/status          (needs Bearer <supabase access token>)
api/fplus/subscribe.js          -> POST /api/fplus/subscribe       (307: F+ is paid in crypto; use checkout)
api/fplus/crypto/checkout.js    -> POST /api/fplus/crypto/checkout (needs Bearer token)
api/store/packs.js              -> GET  /api/store/packs
api/store/coins.js              -> POST /api/store/coins           (needs Bearer token)
api/webhooks/nowpayments.js     -> POST /api/webhooks/nowpayments  (NOWPayments IPN, HMAC-SHA512 verified)
```

Every wrapper is exactly: `module.exports = require("../_handler.js");`

## Environment variables

Already set by the deploy work:

| Key | Value |
| --- | --- |
| `SUPABASE_URL` | `https://hdykkapxsbtbcogkvzaf.supabase.co` |
| `SITE_URL` | `https://flauncher.site` |
| `FPLUS_SUCCESS_URL` | `https://flauncher.site/fplus/success` |
| `FPLUS_CANCEL_URL` | `https://flauncher.site/fplus` |
| `NOWPAYMENTS_IPN_URL` | `https://api.flauncher.site/api/webhooks/nowpayments` |

**You must fill these three in** (they are present but empty — secrets can only be typed into the dashboard):

| Key | Where to get it |
| --- | --- |
| `NOWPAYMENTS_API_KEY` | NOWPayments dashboard → Store settings → API keys |
| `NOWPAYMENTS_IPN_SECRET` | NOWPayments dashboard → Store settings → IPN secret |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase → Project Settings → API keys → the `flauncher_site_server` secret key |

`SUPABASE_ANON_KEY` is also required and must match the site's publishable key
(`sb_publishable_RU_ubR8YbMetWt5OpCC24g_bU-27GTL`).

Until the NOWPayments pair is filled in, the API stays honest instead of failing silently:
`/api/health` answers `200` with `payments_ready: false`, `/api/store/packs` returns the catalogue with
`paymentsReady: false`, and `/api/webhooks/nowpayments` answers `501 not configured`.

## Custom domain

Attach it in Vercel → `f-launcher-payments` → Settings → Domains: **`api.flauncher.site`** (already added).
Then at your registrar:

```
api    CNAME   be0e789a328b7b77.vercel-dns-017.com
```

(The generic `cname.vercel-dns.com` also works.) A custom domain is not a nicety here: this team's projects use
deployment protection (`all_except_custom_domains`), so the site's server-side call to a `*.vercel.app` URL
would be answered with a Vercel login page instead of JSON. The site is configured with
`PAYMENTS_BASE_URL=https://api.flauncher.site` to match.

## NOWPayments checklist

1. IPN callback URL: `https://api.flauncher.site/api/webhooks/nowpayments`
2. IPN secret: paste into Vercel as `NOWPAYMENTS_IPN_SECRET` (the webhook verifies `x-nowpayments-sig`,
   HMAC-SHA512 over the key-sorted JSON body — an empty secret means every callback is rejected).
3. Minimum payment: NOWPayments enforces a floor (about $18 at current rates). The 3-month tier is $8.97, so it
   is served with `payable: false` and the site greys its button out rather than accepting a checkout that the
   gateway would refuse. `/api/fplus/tiers` recomputes this live (cached 5 minutes) from `/v1/currencies`'s
   `min-amount`, so the moment crypto rates move, the badges follow.

## Money rules that are not negotiable

* A member is never marked as owning anything by this server. Purchases land in `purchases` / `entitlements` and
  grant *entitlement* rows (`grant_fplus`, `credit_coins`, `grant_cosmetic`); the launcher enforces F+ on its
  own side.
* All grants happen after a verified IPN, never on the redirect back from the payment page.
* Coin packs: 500/$4.99, 1500/$12.99, 5000/$39.99, 12000/$79.99. F+ is 299¢/month: 3mo $8.97, 6mo $17.94,
  12mo $35.88.

## Rebuilding `_handler.js`

It is generated, not hand-edited. From the launcher repo:

```
npx esbuild server/api/index.ts --bundle --platform=node --target=node20 \
  --format=cjs --minify --outfile=payments-api/api/_handler.js
```

Then copy it into this folder as `api/_handler.js` (keep the name — the underscore is what hides it from
routing).
