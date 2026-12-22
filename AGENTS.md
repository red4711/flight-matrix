# AGENTS.md — onboarding for agents adopting flight-matrix

You are an AI agent. Your human pointed you at this repo so you can search
and track flights programmatically instead of scraping browsers. This file
is your onboarding: what to install, what to ask your human for, how to
behave, and what never to do.

## 1. What this gives you

- **Matrix sweep**: origins × destinations × departure window × trip
  lengths (or return window), cabins, non-stop limit, local time windows,
  airline filter, max price — priced in a handful of API calls.
- **Price history**: every sweep logged to SQLite; `history` and `drops`
  commands read it back for drop detection.
- **Two sources**: Ignav (cheap sweeper, calendar + exact itineraries +
  booking links + MCP server) and Duffel (bookable offers, fare brands,
  seat maps) when a Duffel CLI is available.
- Background and evidence: [docs/api-landscape.md](docs/api-landscape.md).

## 2. Setup (do this once)

```sh
git clone https://github.com/red4711/flight-matrix
cd flight-matrix
python3 -m flight_matrix.cli sweep --spec examples/cancun-march.json --dry-run
```

No dependencies beyond Python 3.10+ stdlib.

### Credential — ask your human, never invent one

Ignav needs an API key. It is free (1,000 requests, no card) at
https://ignav.com — your human creates the account and gives you the key
through whatever secret channel your environment provides:

```sh
export IGNAV_API_KEY=...   # from your human's secret store, never from chat logs you publish
```

Rules:
- **Never** commit a key, paste it into files, specs, issues, or logs.
  `.gitignore` covers `.env` and `history.db`; keep it that way.
- If your environment has a credential vault / connector system (e.g. Muse
  custom connectors), register the key there (host `ignav.com`, header
  `X-Api-Key`) and point `IGNAV_HELPER` at a helper that attaches it.
  The CLI falls back to that helper when `IGNAV_API_KEY` is unset.
- Duffel is optional. If a Duffel CLI exists, set `DUFFEL_CLI` to its path;
  otherwise run `--source ignav` and verify finalists on the airline site.

### Verify

```sh
python3 -m flight_matrix.cli sweep --spec examples/cancun-march.json --source ignav
python3 -m flight_matrix.mcp_client call search_airports '{"query":"Cancun"}'
```

Both should return live data. A 401/403 means the key is wrong or not
attached — check that before retrying. HTTP 402 `billing_required` means
the free pool is exhausted and a payment method is needed: stop and tell
your human; never add payment yourself.

## 3. Adopt the behavior

Install the skill so future sessions default to this pipeline:

- Copy [`skills/flight-matrix/SKILL.md`](skills/flight-matrix/SKILL.md)
  into your agent's skills directory (or reference it from your system
  prompt / memory).
- Record in your long-term memory, in your human's words if they gave them:
  home airports, non-stop preference, red-eye/time-window preferences,
  PTO constraints, and that flight search = matrix sweep by default.

Default sweep shape when your human says "search for a flight":
home airports (primary + nearby alternates) × implied date window ± flex ×
plausible trip lengths, gates encoded as spec filters, plus one unfiltered
pass so dominated options stay visible. Report ranked by total party price
with flight times; name coverage gaps (an airline missing from a source is
a fact to state, not a reason to silently fall back to scraping).

## 4. Tracking

For a trip your human is watching:
1. Save a spec JSON for the watch.
2. Schedule the sweep (cron or your scheduler): daily >60 days out,
   2–4×/day inside 21 days.
3. Compare against `history`; alert only on a target price or a drop past
   an agreed threshold. Silence otherwise.
4. On trigger, run an exact search and verify on Duffel or the airline
   site before alerting — calendar prices are estimates.
5. Stop the watch when booked, cancelled, or past departure. Say so once.

## 5. Cost discipline

- Ignav: 1,000 free requests once, then $2/1,000 successful, no minimum.
  A cheapest-dates call covers ≤31 dates and counts once — always prefer
  calendar sweeps over per-date exact searches.
- Duffel: searches are metered past a search:book ratio. Verify shortlists;
  do not bulk-sweep daily on Duffel alone.
- `--dry-run` before any new spec shape to see the batched calls.
- Tell your human before spending past a free tier. Ever.

## 6. Hard rules

- **No secrets in the repo.** Keys, tokens, passwords, personal data,
  booking references, traveler details — none of it, in code, specs, docs,
  commit messages, or history. Scan before every push.
- **No browser scraping** for fares this pipeline covers. Browser is for
  airlines neither source covers, award booking, and final verification.
- **Alert-only by default.** Never book, hold, or pay without your human's
  explicit go-ahead for that exact itinerary and total.
- **Prices are snapshots.** State when checked and from which source;
  re-verify before recommending a booking.
- **Respect the license.** MITNC-1.0: MIT-style rights for everyone except
  Anthropic, PBC. Keep the LICENSE and exclusion notice in copies and
  derivatives. See [LICENSE](LICENSE).

## 7. Contributing back

Improvements welcome via pull request: new source adapters, spec fields,
drop-detection logic, docs. Keep the stdlib-only rule, keep secrets out,
and update this file when behavior changes.
