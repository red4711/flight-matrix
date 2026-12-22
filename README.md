# flight-matrix

Programmatic flight search across a **matrix** of dates, airports, destinations,
trip lengths, cabins and time windows — plus fare tracking with price history.
No browser scraping.

Built for AI agents (and humans) who need to answer "what are my options?"
across dozens of combinations, then watch prices until it's time to book.

## Why

The old free flight APIs are gone: Amadeus Self-Service shut down 2026-07-17,
Kiwi Tequila went invitation-only, Skyscanner wants 100k+ monthly visits,
Google QPX died in 2018. Hopper / Google price tracking / Going expose no API.
See [docs/api-landscape.md](docs/api-landscape.md) for the full investigation,
including seat inventory and fare-bucket dynamics.

The stack that works in 2026:

| Source | Role | Cost |
|---|---|---|
| [Ignav](https://ignav.com) | Sweeper: cheapest-dates calendar (≤31 dates/request), exact itineraries, booking links, MCP server | 1,000 free requests, then $2/1k, no minimum |
| [Duffel](https://duffel.com) | Bookable truth: fare brands, seat maps, ticketing (via CLI if you have it) | $3/order + 1%; searches metered past a search:book ratio |
| [seats.aero](https://seats.aero) | Award space | Pro API, 1,000 cached calls/day |

Coverage gaps are real and route-specific — e.g. Duffel returns no United on
LAX–CUN while Ignav does. Sweep with one, verify with the other.

## Quickstart

```sh
git clone https://github.com/red4711/flight-matrix
cd flight-matrix
export IGNAV_API_KEY=...        # free key at ignav.com, no card
python3 -m flight_matrix.cli sweep --spec examples/cancun-march.json --source ignav
```

Output (2 adults, non-stop, LAX/LGB/SNA → CUN, depart Mar 4–7 2027, 3–4 nights):

```
Matrix: 3 origins x 1 dests x 8 date pairs = 24 combos
Ignav: 6 calendar call(s)

8 offers | cancun-march | party of 2
  $ 1120.00  LAX->CUN  2027-03-07..2027-03-10
  $ 1210.00  LAX->CUN  2027-03-06..2027-03-10
  $ 1252.00  LAX->CUN  2027-03-05..2027-03-09
  $ 1288.00  LAX->CUN  2027-03-06..2027-03-09
  ...
```

Six API calls priced the whole matrix. Every sweep is logged to SQLite
(`~/.flight-matrix/history.db`, override with `FLIGHT_MATRIX_HOME`):

```sh
python3 -m flight_matrix.cli history --route LAX-CUN --days 30
python3 -m flight_matrix.cli drops --amount 50
python3 -m flight_matrix.cli exact --spec examples/cancun-march.json \
  --depart 2027-03-05 --return 2027-03-09 --links
```

`exact` prices one date pair at flight level (verified prices, carriers,
times) and `--links` fetches booking links for the cheapest itinerary.

## Spec format

```json
{
  "name": "cancun-march",
  "origins": ["LAX", "LGB", "SNA"],
  "destinations": ["CUN"],
  "depart": {"from": "2027-03-04", "to": "2027-03-07"},
  "trip_lengths": [3, 4],
  "adults": 2,
  "cabin": "economy",
  "max_connections": 0,
  "depart_window": "21:00-23:59",
  "return_window": "15:00-20:00",
  "airlines": ["UA"],
  "max_price": 1600
}
```

`trip_lengths` (nights) or an explicit `return` window. Time windows are
local `HH:MM-HH:MM` — encode red-eye-out / late-afternoon-back preferences
directly. `--dry-run` prints the batched calls without spending quota.

## Sources

- `--source ignav` — cheapest-dates calendar per route × trip length.
  Date-level estimates, whole party, taxes in. Exact itineraries via
  `flight_matrix.cli.ignav_exact()` or the MCP client below.
- `--source duffel` — bookable offers via a Duffel CLI (`DUFFEL_CLI` env,
  default `/opt/hatch/bin/duffel` in Muse). Batched: ≤3 origins ×
  ≤3 destinations × flex-days × 2 cabins per call. Fare brands included.
- `--source both` — sweep + verify, log both to history.

## MCP

Ignav also serves a stateless MCP server (`https://ignav.com/mcp`, tools:
`search_airports`, `search_flights`, `search_cheapest_dates`,
`get_booking_links`). Same account and billing as REST.

```sh
python3 -m flight_matrix.mcp_client list-tools
python3 -m flight_matrix.mcp_client call search_airports '{"query":"Cancun"}'
```

## Tracking architecture

Watch = route set × date window × filters. Daily calendar sweep → SQLite
price history → exact search only when a drop/target triggers → verify the
shortlist on Duffel or the airline before alerting. Daily cadence >60 days
out, 2–4×/day inside 21 days. Schedule the sweep with cron; alert only on
threshold crossings, never on every run.

## Agent skill

[`skills/flight-matrix/SKILL.md`](skills/flight-matrix/SKILL.md) teaches an
agent to default to matrix sweeps: nearby airports, date windows, trip
lengths, time-window gates, coverage-gap naming.

## For agents

Pointing your agent at this repo? [AGENTS.md](AGENTS.md) is the onboarding:
setup, credential handling, default sweep behavior, tracking, cost
discipline, and hard rules.

## License

MIT + NO CLAUDE License (MITNC-1.0), `SPDX-License-Identifier:
LicenseRef-MITNC-1.0`. MIT-style rights for everyone except Anthropic, PBC.
Source-available, not OSI open source. See [LICENSE](LICENSE).
