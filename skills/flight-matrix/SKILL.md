---
name: flight-matrix
description: Programmatic flight search across a matrix of dates, airports, destinations, cabins and time windows, plus fare tracking with price history. Use whenever the user asks to search or track flights — default to sweeping the full matrix (nearby airports, date range, trip lengths) instead of a single date pair, and never rely on browser scraping when this pipeline covers it.
---

# Flight Matrix

CLI: `python3 -m flight_matrix.cli` (repo: https://github.com/red4711/flight-matrix)
History: SQLite at `~/.flight-matrix/history.db`

## Default behavior
When the user asks to search for a flight, sweep the matrix by default:
- Origins: their home airports (primary + nearby alternates) unless they name one.
- Dates: the window they imply ± flex; multiple trip lengths when PTO math matters.
- Filters from context: non-stop preference, red-eye out / late-afternoon return,
  PTO constraints — encode as `depart_window` / `return_window` /
  `max_connections` in the spec, but also run one unfiltered pass so dominated
  options stay visible.
- Report ranked by total party price with flight times, judged against their
  gates. Name coverage gaps (e.g. an airline missing from one source).

## Sources
- **Ignav** (sweeper): cheapest-dates calendar ≤31 dates/request, exact
  itineraries, booking links, MCP server. $2/1k after 1k free. Key via
  `IGNAV_API_KEY` env or a connector helper; never paste keys in chat/files.
- **Duffel** (bookable verifier): fare brands, seat maps, ticketing. Batched
  calls only. Respect the search:book ratio; verify shortlists, don't
  bulk-sweep daily on Duffel alone.
- Browser only for: airlines neither source covers, award booking,
  airline-site verification before booking.

## Commands
- `sweep --spec <spec.json> [--source duffel|ignav|both] [--dry-run]`
- `history --route LAX-CUN --days 30`
- `drops --amount 50`

## Tracking
Daily cron per active watch: run sweep, compare vs history, alert only on
target/drop threshold. Daily cadence >60d out, 2–4×/day inside 21d.
