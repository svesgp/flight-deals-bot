# Free hosting: Cloudflare Worker (live mode)

The GitHub Pages site runs the app in **demo mode** (no backend). For **live**
Amadeus/Duffel/LLM calls you need a tiny CORS proxy — but `proxy.py` is an
*open relay* meant for localhost only, so do **not** deploy it as-is.

This directory contains a hardened **Cloudflare Worker** that only forwards to
a fixed allowlist of API hosts (`api.amadeus.com`, `api.duffel.com`,
`api.z.ai`) and only from the app's own origin.

## Why Cloudflare Workers
- Free: 100,000 requests/day.
- Always-on (no sleep/cold-start spin-up like Render's free tier).
- Global edge, no credit card required.

## Deploy (2 minutes, no local Python needed)

1. Create a free Cloudflare account (if you don't have one) at
   https://dash.cloudflare.com/sign-up.
2. From this `worker/` directory:
   ```bash
   npm create cloudflare@latest   # or skip if you already have wrangler
   npx wrangler deploy
   ```
   `wrangler` will open a browser to log in, then print your Worker URL, e.g.
   `https://flight-deals-proxy.<your-subdomain>.workers.dev`.
3. Open the app (https://svesgp.github.io/flight-deals-bot/) → **Settings**
   (gear icon) → paste that Worker URL into **"CORS proxy base URL"**.
4. Enter your z.ai LLM key and/or Amadeus/Duffel credentials in the same
   Settings panel (kept only in your browser's localStorage). Live search and
   the conversational LLM now work.

## If you deploy the front-end somewhere else
Add that origin to `ALLOW_ORIGINS` in `proxy.js` and redeploy
(`npx wrangler deploy`). Only allowlisted origins may use the proxy.

## Allowlisting a new upstream API
Add its hostname to `ALLOW_HOSTS` in `proxy.js` and redeploy.
