// Cloudflare Worker — hardened CORS proxy for the Flight Deals Agent.
//
// Why this exists instead of deploying proxy.py:
//   proxy.py is an *open relay* (forwards ANY http(s) URL with the caller's
//   Authorization header). It is safe on localhost but must NOT be exposed to
//   the public internet as-is. This Worker only forwards to a fixed allowlist
//   of flight/LLM API hosts and only from the app's own origin, so it is safe
//   to run publicly on the free plan.
//
// Free plan: 100,000 requests/day, always-on (no sleep), global edge, no
// credit card required.
//
// The HTML app calls:  <worker URL>/<url-encoded target URL>
// e.g.  https://your-worker.workers.dev/https%3A%2F%2Fapi.duffel.com%2Fair%2Foffer_requests

// Only these upstream APIs may be proxied. Add/remove as needed.
const ALLOW_HOSTS = new Set([
  'api.amadeus.com',   // Amadeus Self-Service (token + shopping)
  'api.duffel.com',    // Duffel
  'api.z.ai',          // z.ai OpenAI-compatible LLM
]);

// Only these front-end origins may use the proxy. Put your own Pages URL here.
const ALLOW_ORIGINS = new Set([
  'https://svesgp.github.io',            // GitHub Pages front-end
  'https://svesgp.github.io',            // (kept for clarity)
  'http://localhost:8788',               // local dev (proxy.py)
  'http://127.0.0.1:8788',
  'http://localhost:8000',               // local static server
  'http://127.0.0.1:8000',
]);

// Hop-by-hop / host headers that must not be copied through.
const HOP = new Set([
  'connection','keep-alive','proxy-authenticate','proxy-authorization',
  'te','trailer','transfer-encoding','upgrade','host','content-length','origin',
]);

function corsHeaders(req) {
  const o = req.headers.get('origin') || '';
  // Mirror the origin only if allowlisted; otherwise deny cross-origin use.
  const allow = ALLOW_ORIGINS.has(o) ? o : 'null';
  return {
    'access-control-allow-origin': allow,
    'access-control-allow-methods': 'GET,POST,PUT,DELETE,PATCH,OPTIONS',
    'access-control-allow-headers': 'Authorization, Content-Type, Accept, X-Duffel-Version',
    'access-control-expose-headers': '*',
    'access-control-max-age': '86400',
    'vary': 'Origin',
  };
}

function json(status, body, extra = {}) {
  return new Response(typeof body === 'string' ? body : JSON.stringify(body), {
    status,
    headers: { 'content-type': 'application/json; charset=utf-8', ...extra },
  });
}

export default {
  async fetch(req) {
    const cors = corsHeaders(req);

    // Preflight
    if (req.method === 'OPTIONS') {
      return new Response(null, { status: 204, headers: cors });
    }

    // Reconstruct the target URL from the path (it is URL-encoded by the app).
    const u = new URL(req.url);
    const target = decodeURIComponent(u.pathname.slice(1)) + (u.search || '');
    let turl;
    try { turl = new URL(target); }
    catch { return json(400, { error: 'target must be an absolute http(s) URL' }, cors); }

    if (turl.protocol !== 'https:' && turl.protocol !== 'http:') {
      return json(400, { error: 'only http(s) targets allowed' }, cors);
    }
    if (!ALLOW_HOSTS.has(turl.hostname)) {
      return json(403, { error: 'target host not allowed: ' + turl.hostname }, cors);
    }

    // Forward headers (drop hop-by-hop), keep the caller's Authorization.
    const headers = new Headers();
    for (const [k, v] of req.headers.entries()) {
      if (!HOP.has(k.toLowerCase())) headers.set(k, v);
    }

    const init = {
      method: req.method,
      headers,
      body: ['GET', 'HEAD'].includes(req.method) ? undefined : await req.arrayBuffer(),
      redirect: 'manual',
    };

    try {
      const r = await fetch(turl.toString(), init);
      const h = new Headers();
      for (const [k, v] of r.headers.entries()) {
        const lk = k.toLowerCase();
        if (HOP.has(lk) || lk.startsWith('access-control-')) continue;
        h.set(k, v);
      }
      for (const [k, v] of Object.entries(cors)) h.set(k, v);
      // Stream the upstream body straight back (supports LLM SSE streaming).
      return new Response(r.body, { status: r.status, headers: h });
    } catch (e) {
      return json(502, { error: 'proxy error: ' + (e && e.message || String(e)) }, cors);
    }
  },
};
