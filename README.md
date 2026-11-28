# Flight Deals Agent

An **agentic AI bot that fetches the best round-trip flight deals across
airlines and ranks them by price**. It runs as a single self-contained HTML
page — no build step, no server framework. The agent asks clarifying
questions, searches live airline APIs, guards your budget, filters stops,
shows a cheapest-day calendar heatmap, and tracks deal alerts.

## Files

| File | What it is |
| --- | --- |
| `flight-deals-bot.html` | The whole app (UI + agent + API clients). Open this in a browser. |
| `proxy.py` | Tiny local CORS proxy (Python stdlib only). Needed only for live mode. |
| `README.md` | This file. |

## Two modes

### 1. Demo mode (zero setup) — default
Open `flight-deals-bot.html` in any modern browser. It works **offline**
with a realistic simulated airline dataset. You get the full agentic
experience — clarifying questions, ranked fare cards, budget guard, calendar
heatmap, deal alerts — without any keys. Use this to try the bot and to
develop against.

> Without an **LLM API key**, the app uses a capable built-in offline agent
> (rule-based) so it stays fully conversational and useful. Add an LLM key to
> get the full LLM-driven agentic loop (proactive re-planning, free-form
> suggestions).

### 2. Live mode (real fares from Amadeus / Duffel)
1. **Start the proxy** (browsers block direct calls to these APIs — they send
   no CORS headers):
   ```bash
   python proxy.py            # http://127.0.0.1:8788
   ```
2. Open the app → **⚙ Settings**:
   - **Data source**: pick *Amadeus* or *Duffel*.
   - **LLM**: base URL (`https://api.z.ai/api/paas/v4` for z.ai / GLM, or any
     OpenAI-compatible endpoint), model (e.g. `glm-4.5`), and your API key.
   - **Flight API credentials**: Amadeus client ID/secret (free Self-Service
     tier at developers.amadeus.com) **or** a Duffel live key (duffel.com).
   - **CORS proxy base URL**: `http://127.0.0.1:8788`
3. Save. The badge in the header turns green (`amadeus` / `duffel`) when keys
   are present and the proxy is reachable.

Keys live only in your browser's `localStorage` and are sent straight to the
API via the local proxy. Nothing is logged or stored remotely.

## Features
- **Round-trip search**, ranked **cheapest first** across airlines.
- **Agentic + proactive**: asks for missing trip details, suggests cheaper
  nearby dates / airports, warns on budget, recommends when to book.
- **Budget guard**: filters out fares above your budget and flags them.
- **Stops filter**: nonstop / ≤1 / ≤2 / any.
- **Calendar heatmap**: ±N-day grid of the lowest fare per
  departure/return combo, so you can see the cheapest day to fly.
- **Deal alerts**: save a trip and re-check its price on demand
  (🔔 button) — the bot reports price drops.
- **Modern chat UI** (Linear/ChatGPT vibe), responsive down to phone width.

## Tool-calling
When an LLM key is set, the agent uses OpenAI-style function calling with
these tools: `search_flights`, `get_calendar_heatmap`, `set_budget`,
`set_stops_preference`, `save_deal_alert`, `list_deal_alerts`,
`check_deal_alerts`. Flight cards, the heatmap and alert lists render
inline as rich UI — the LLM only writes the surrounding summary.

## Honest limitations
- **No background push notifications**: a static page can't poll in the
  background. Deal alerts are checked when you click 🔔 or ask the bot.
- **Calendar heatmap makes several API calls** (one per day combo). In live
  mode keep the window small (the agent defaults to ±1–2 days).
- **Booking links**: Amadeus/Duffel don't return a bookable deep link in the
  search response, so the "View" button opens a Google Flights search for the
  same route/dates as a convenience comparison.
- **Amadeus currency**: results are requested in your set currency; Duffel
  returns the offer's native currency.
- **API terms & cost**: live airline APIs are subject to your provider's
  rate limits and pricing. Demo mode costs nothing.

## Try these
- *Cheapest SIN to BKK, 5 Dec to 12 Dec, 2 adults, under $500*
- *London to Tokyo around 14–23 March, budget £900, 1 stop max*
- *Show me the cheapest days to fly New York to Paris in the second week of February*
- *Save an alert for SIN→BKK 5–12 Dec* → then later: *check my alerts*
