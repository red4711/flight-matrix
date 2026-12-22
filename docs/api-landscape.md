# Programmatic Flight Search, Fare Tracking, Seat Inventory & Revenue Management for a Personal AI Agent (Dec 2026)

Read 2026-12-22. `verified live` = opened in research browser that day; otherwise `index` (search-index excerpts, many dated Nov–Dec 2026). Prices USD unless stated.

## Summary

**The landscape changed decisively in 2024–2026: the old free doors closed.** Amadeus Self-Service was decommissioned 17 July 2026, Kiwi Tequila went invitation-only in May 2024, Skyscanner requires >100k monthly visits, and Google QPX Express has been dead since 2018. In their place a new tier of cheap, self-serve, *search-only* APIs (Ignav, SearchApi/SerpApi Google-Flights JSON, Kiwi's free MCP) plus Duffel for bookable GDS/NDC offers is what indie/agent builders actually use.

**Ranked for 50–200 route/date combos checked daily, no browser scraping:**

1. **Primary (cash, flex dates): Ignav** — $2/1,000 successful requests, no minimum/rate limit, 31-day cheapest-dates in 1 request. 50–200 exact searches/day ≈ **$3–12/mo**; with calendars, often <$2/mo. Indicative prices + booking links, not ticketing.
2. **Primary (bookable truth / fare brands / seat maps): Duffel** — real bookable offers, $3/order + 1% Managed Content; searches free only up to 1,500:1 search:book, then $0.005/search. With zero bookings that is $7.50–30/mo for the workload above *and* fair-use/KYC risk, so use it to verify shortlists, not as the daily sweeper.
3. **Fallback / Google coverage incl. Southwest cash: SearchApi** ($40/mo, 10,000 searches, calendar up to 200 days) or SerpApi free 250/mo for spot checks; **Kiwi MCP** free/keyless for ad-hoc.
4. **Award: seats.aero Pro API** ($12.99/mo or $109.99/yr in Dec 2026 sources; older $9.99) — 1,000 cached calls/day, personal use; live search via its MCP/OAuth, not Pro REST.
5. **Seat/fare-class visibility: ExpertFlyer Premium** ($10.99/mo annual) for human/alert use — **no API, scraping expressly prohibited**. Programmatically you get Duffel seat maps (available vs not, per offer) and fare-brand offers, not Y9/B9 counts.

Still requires browser/human: Southwest points/Companion Pass, most airline-direct award booking, ExpertFlyer queries, ITA Matrix advanced routing, portal (Chase/Amex/Bilt) pricing, and final booking on many carriers.

---

## 1. Duffel API

- **Coverage:** 300+ airlines via NDC/GDS/LCC, ~30 direct connections (index, Nov–Dec 2026: https://parallel.ai/articles/flight-search-api ; https://dev.mercdev.com/what-we-do/all-services/articles/travel-api-integration-gds-ndc-2026/). Results are **bookable offers** with slices/segments, baggage, `total_amount`, fare conditions; orders return airline booking reference.
- **Southwest — conflicting / per-organisation:** Duffel's own page lists Southwest, accessed via Travelport GDS (index: https://duffel.com/flights/airlines/southwest). Southwest's corporate page says OTAs/metasearch are *not* approved for GDS content, ticketing only by ARC-accredited US agencies, USD only (index: https://www.southwest.com/corporate-travel/account-management/). A Nov 2026 agent-toolkit note reported a personal Duffel key returning zero WN offers while a Duffel-backed white-label returned 418 matching southwest.com (index: https://www.claudemarket.ai/skills/borski/travel-hacking-toolkit/lessons-learned). **Conclusion: do not assume WN on a personal key; test your org.** No award/points pricing in any case.
- **Pricing (verified live 2026-12-22, https://duffel.com/pricing):** $3.00/confirmed order, 1% of order value Managed Content (Duffel's 5 IATAs, so no own accreditation), $2/paid ancillary, 2% FX, **$0.005 per excess search above 1,500:1 search-to-book ratio**. Duffel's own example: 10 orders → 15,000 free searches; 25,000 searches → $50 excess. Corollary competitors note: **zero orders = zero free searches, every search $0.005** (index: https://flightpowers.com/compare/duffel).
- **Access — individual?** Test mode self-serve, instant `duffel_test_` tokens, simulated Duffel Airways. Live mode requires email verification, business/company info, KYC and payment details; services agreement frames use as "solely for your business operations" and allows capping excessive search-to-order ratios (index: https://duffel.com/services-agreement ; https://travorahub.com/blog/duffel-for-travel-agencies-guide). Community MCP guides report "Personal Use" accepted in company field (index: https://github.com/authrain-cloud-abdullahformuli/flights-mcp), but that is not a Duffel guarantee. Treat live access as *possible for an individual/sole trader, not a right*, and search-only high-volume use as contractually fragile.
- **Search efficiency:** One `POST /air/offer_requests?return_offers=true` per origin/destination/date-pair/cabin. Slices support one-way/round-trip/multi-city, `cabin_class` (economy/premium_economy/business/first), `max_connections`, departure/arrival time windows (index: https://raw.githubusercontent.com/borski/travel-hacking-toolkit/main/plugins/travel-hacking-toolkit/skills/duffel/SKILL.md). **No flex-date calendar and no multi-airport fan-out in one call** — N dates × M airports × cabins = N×M×cabins searches, each counting toward the ratio. City/metro codes can collapse some airports where supported; verify per market.
- **Limits/expiry:** Community skills cite 60 requests/60s (index, same skill URL above); Duffel docs document 429 `rate_limit_error` without a simple public quota in excerpts read (index: https://duffel.com/docs/api/overview/response-handling). Offers carry `expires_at`, **usually 15–30 minutes**; expired offers cannot be ordered — re-search (same Duffel docs URL). Supplier timeout default ~20s (2–60s); client timeout ≥130s recommended. So Duffel is slow/expensive as a sweeper, excellent as verifier/booker.
- **Seat maps:** see §8.

## 2. Amadeus Self-Service — dead; Enterprise & Travel Builder remain

- **Shutdown (index, multiple concordant):** Feb 2026 letter pausing registrations; **17 July 2026 portal decommissioned, self-service keys disabled, SDK repos archived**; Enterprise portal/APIs unaffected, contract-only (https://apihiver.com/blog/amadeus-api-alternatives ; https://www.airlabs.co/amadeus-self-service-api-shutdown ; https://www.reservationhub.net/amadeus-self-service-api-alternative). Amadeus's own developer site banner says the same (index: https://developers.amadeus.com/?ref=apilist.fun). Historical free tier / Flight Offers Search / cheapest-date (`flight-dates`) / Seatmap Display endpoints are therefore **not available to new or existing self-service users** — any tutorial using `test.api.amadeus.com` is stale (host had no DNS in Nov/Dec 2026 checks).
- **Enterprise:** 100+ APIs incl. shopping/seatmap, by request, commercial agreement, certification, unpublished pricing. Not a personal-agent option.
- **Amadeus Travel Builder (new, Sep 2026, Anthropic/Claude Code beta):** free package with usage/content limits, live production flight search with merchant deep links (not booking), separate key request; merchant list reportedly 22 airlines on 18 Dec 2026 (index: https://amadeus.com/en/engineering-blog/articles/amadeus-travel-builder-plugin-claude-code ; https://ignav.com/docs/amadeus-self-service-shutdown). Worth requesting as a free supplementary source, too narrow/limited as primary. Exact quota not published in sources read.

## 3. Other flight APIs

| Option | Access (individual?) | Pricing / limits (Dec 2026, index unless noted) | Coverage / freshness / bookable? |
|---|---|---|---|
| **Ignav** (new; not in original list, now central) | Self-serve, email verify, no card to start | **Verified live** https://ignav.com/pricing : 1,000 free requests *once* (not monthly), then $2/1k first 100k/mo, $1.50/1k to 1M, $1/1k above; $0 minimum, no rate limits, only successful billed, optional spend cap. One request = one fare search, one cheapest-dates (≤31 dates), one booking-link lookup, or airport search | Live indicative fares, one-way/RT/open-jaw/multi-city (1–4 legs), cabin/stops/bags/time-window/airline/market filters, metro codes; cheapest-dates prices explicitly *unverified estimates*, exact search may differ (https://ignav.com/docs/cheapest-dates). Booking links out; **no ticketing, seat maps, fare rules**. No Southwest per toolkit notes. Vendor is young/small — coverage must be benchmarked on your routes |
| **Kiwi Tequila** | **Invitation-only since 30 May 2024**; existing partners keep access; prospective affiliates emailed to affiliates@kiwi.com (https://flightpowers.com/compare/kiwi-tequila ; https://parallel.ai/articles/flight-search-api) | Not published | Virtual interlining/self-transfer strength; irrelevant if you can't get in |
| **Kiwi MCP** `mcp.kiwi.com` | Free, no key/account (handshake verified by third parties 6 Oct & 8 Dec 2026: https://flightpowers.com/guides/best-travel-mcp-servers-2026) | Free; no published rate limit/SLA/terms naming the MCP | `search-flight`: one-way/return, city/airport, date flexibility (README ±3 days; later tool description up to ±10/range), cabin, bags, self-transfer; booking link per result. Curated/chat-oriented, not a documented REST product — great ad-hoc, risky as sole daily pipeline |
| **Skyscanner Travel API** | Approved businesses only, **>100,000 monthly visits**, commercial agreement; individuals/low-traffic explicitly ineligible (https://www.anchorterminal.com/tools/skyscanner) | Free to partners, revenue share unpublished; 100 flight-search creates/min | Live + indicative fares, deep links, no booking. Not accessible personally |
| **Travelpayouts / Aviasales Data API** | Affiliate signup → token in profile (https://support.travelpayouts.com/hc/en-us/articles/203956083-Requirements-for-Aviasales-data-API-access) | Free to affiliates; cache-yourself-24h guidance | **Cached** prices from Aviasales user searches, stored 2–7 days; main method = cheapest found in last 48h; month/week calendars, popular destinations (https://support.travelpayouts.com/hc/en-us/articles/203956163-Aviasales-Data-API). Market-biased (default RU), rare routes empty, prices "from", links out. Live-search API separate, on request, strict display rules. Useful free trend/discovery layer, never bookable truth |
| **SerpApi Google Flights** | Self-serve individual | Free 250/mo (50/hr); $25/1,000; $75/5,000; $150/15,000; $275/30,000 (index Nov–Dec 2026: https://apihiver.com/blog/serpapi-google-flights-alternatives ; https://www.travelquay.com/blog/best-google-flights-apis/). Only successful searches counted | Scraped Google Flights JSON: best/other flights, price insights/history, bags/time filters; **round trip needs a second `departure_token` request, booking options a `booking_token` request** — budget 2–3×. Separate Calendar API = price/date in one request. Indicative, not bookable; Google sued SerpApi in Dec 2025 (index: https://busyless.space/seo-apis/serp/serpapi) — vendor/legal risk, mitigated by their indemnity on higher plans |
| **SearchApi** | Self-serve individual | 100 free at signup (one-time); **$40/mo 10,000; $100/35,000; $250/100,000** = $4→$2.50/1k (index: https://www.travelquay.com/blog/best-travel-apis/ ; https://scavio.dev/blog/best-google-flights-price-apis-2026) | Google Flights + **Calendar up to 200 outbound days / 200 RT combos in one request**, deals, price history. Same 2nd-call-for-return caveat. Best Google-data value at volume; flat fee wastes money below ~2k searches/mo vs Ignav |
| **Cheaper Google scrapers** (FlightPowers $10/2,500, Serpent $0.35/1k PAYG, HasData, Scavio, Apify actors) | Self-serve/RapidAPI | As listed in Dec 2026 comparisons (https://flightpowers.com/guides/flight-price-api ; https://apiserpent.com/blog/searchapi-google-flights-api-alternative) | Same underlying Google data, thinner track record/support. Serpent PAYG is arithmetically cheapest; reliability unproven in sources read |
| **Aviationstack** | Self-serve | Free 100/mo non-commercial; $49.99/10k, $149.99/50k (https://apihiver.com/blog/flight-status-api-pricing) | **Status/schedules/routes only — no fares.** Wrong tool for pricing |
| **FlightAware AeroAPI** | Self-serve personal | $0.005/result set (15 records) flight lookup; Personal up to $5 free/mo, Standard $100/mo minimum (same URL above) | **Tracking/status/history/alerts only — no fares/booking.** Right tool post-booking |
| **Google QPX / ITA Matrix** | QPX Express shut **10 Apr 2018**; QPX Enterprise bespoke contract, no public docs/pricing. ITA Matrix free web UI, **no API**, no booking (https://duffel.com/blog/google-flights-api ; https://flightbyte.dev/guides/google-flights-api) | — | Matrix remains best human tool for routing/fare-construction rules; agent use = browser |
| **seats.aero / PointsYeah / AwardTool** | See §7 | See §7 | Award only |

## 4. Unofficial / reverse-engineered

- **`fast-flights`** (AWeirdDev/flights, MIT, pip `fast-flights`): encodes Google Flights protobuf `?tfs=` queries, parses JS data (v3); one-way/RT/multi-city, filters; optional Playwright/BrightData/SearchApi integrations (index: https://github.com/AWeirdDev/flights). Free, fast, no quota — and explicitly a scraper: Google can change format/block IPs; EU consent friction; internal `GetShoppingResults` mode warns "get ready to get banned" in its own README.
- **`fli`** (punitarani/fli, PyPI `flights`, MIT): reverse-engineered Google `batchexecute` RPC, CLI + MCP + date sweeps (≤61 days/request historically), 10 req/s self-limit, curl-cffi impersonation (index: https://punitarani.github.io/fli/). **Degraded Aug 2026** when Google gated internal RPCs: now reads public page, ~20–45 itineraries, no multi-city/booking options, some filters dropped, date sweeps 1 fetch/date capped 93 (index: https://onei.ai/mcps/fli-flights-mcp). Forks (trvl, gfly) add throttles/circuit-breakers — evidence practitioners treat ban risk as the main design constraint.
- **Airline-direct unofficial APIs:** US majors' NDC/direct-connect (American, United, Delta, Southwest SPS) are partner/contract-only with certification; Southwest SPS is corporate-booking-tool only, no public docs/signup (index: https://www.southwest.com/corporate-travel/account-management/ ; https://api.sh/southwest-airlines-api). Lufthansa Group historically offered a public developer API — not verified current in this pass. Scraping airline sites (esp. Southwest, award sites) breaches most ToS; Air Canada v. seats.aero (filed Oct 2023, still litigated 2026 per index) shows real legal exposure at scale, though US courts have generally not treated public-page scraping as CFAA hacking. **For a personal agent: low-volume personal use = practical risk is blocks/account loss, not lawsuits; do not build a product or high-frequency sweeper on it, and never solve CAPTCHAs / rotate identities to evade.**
- Reliability verdict: unofficial Google libs are excellent *free fallback/cross-check* and include Southwest cash; they are not a dependable daily pipeline (breakage Aug 2026 is the proof).

## 5. Fare-tracking services — no APIs

- **Hopper:** consumer app price prediction/watch; HTS B2B APIs are signed commercial partnerships (fintech ancillaries/CFAR), no public portal/sandbox/OpenAPI, no verified official MCP (index: https://supergood.ai/api-report-card/hopper). Prediction accuracy claims (95%) date to 2019, methodology unpublished (index: https://faretracker.ai/blog/will-my-flight-price-drop).
- **Google Flights Track prices:** email alerts per route/dates or "any dates", signed-in only, no API/webhook/export; calendar prices update ~daily (index: https://support.google.com/travel/answer/2475306?hl=en-NA&co=GENIE.Platform%3DDesktop ; https://airfarehacks.com/google-flights-guide/). Price insights (low/typical/high, "unlikely to drop") are accessible programmatically only via SerpApi/SearchApi JSON.
- **Going (Scott's Cheap Flights):** Premium $49/yr, Elite $199/yr (Nov 2026); **no public API found**, email/app alerts only (index: https://zacharyburrabel.github.io/point-search-tool/index.html). Same for Thrifty Traveler etc. — treat as human deal feed, optionally parse your own inbox.
- Conclusion: **you must build tracking yourself** (scheduled API polls + own price history + alerts). No vendor webhook substitutes.

## 6. Practical architecture for 50–200 combos/day

Arithmetic (30-day month, 1 exact search per combo per day = 1,500–6,000 searches):

| Source | Monthly cost at 1,500 / 6,000 | Notes |
|---|---|---|
| Ignav exact | **$3 / $12** | PAYG, no waste; booking-link lookup +$0.002 only when acting |
| Ignav cheapest-dates | Often **$0.50–3** | 1 request covers ≤31 departure dates (fixed stay length for RT). E.g. 20 routes × 1 calendar/day = 600 req = $1.20. Then exact-search only dates that moved |
| Duffel (0 bookings) | $7.50 / $30 excess fees | + KYC/fair-use risk; 1 booking/mo makes first 1,500 free |
| SearchApi | $40 flat (≤10k) | Wins only if you also use calendar/deals/hotels or >~10k Google searches; calendar collapses date sweeps |
| SerpApi | $75 (5k plan) / $150 (15k) | RT double-counting makes it worse; free 250/mo = ~8/day spot checks |
| Travelpayouts / Kiwi MCP / fli | $0 | Cached / curated / fragile respectively |

**Recommended pipeline:**
1. **Define watches as (origin set, destination set, date window, stay length, cabin, time windows, max stops, bags)** — not enumerated combos. Expand metro codes (NYC/LON/PAR) once.
2. **Daily sweep with calendars first** (Ignav cheapest-dates per route/window; SearchApi calendar if already paying). Store every observation `(route, dates, cabin, filters, market, price, observed_at, source)` in SQLite — your history is the asset no API sells. Dedupe: Ignav may reuse results ≤30 min with original `observedAt` (index: https://docs.page/gusgordon/ignav-swift/fare-calendars).
3. **Exact-search only triggers:** price below target, >X% / >$Y drop vs 7/30-day median, or new low. That converts 200 combos/day into a handful of exact + Duffel verification calls.
4. **Verify before alerting/booking:** Duffel offer (fare brand, bags, bookable total, expiry) and/or airline/Google link. Google/Ignav prices can differ from GDS fare-class prices — one toolkit test found Duffel $271/$325 vs SerpApi $541 same flight (index: https://github.com/tech1-baps/travel-hacking-toolkit/blob/HEAD/skills/lessons-learned/SKILL.md); treat metasearch as discovery, Duffel/airline as truth.
5. **Cadence:** daily is plenty >60 days out; 2–4×/day inside 21 days or for award space; hourly only for a specific flight you're about to buy. Cache airport lookups forever, exact searches 15–30 min, calendars 6–24h. Set Ignav spend cap; alert on quota/billing anomalies.
6. **Market/POS:** Ignav supports 98 markets — checking another POS can surface different fares, but ticketing/consumer-law implications follow the market; Duffel/SerpApi don't offer equivalent market selection per toolkit notes. Don't silently book in a market you can't service.

**What heavy users/indie hackers actually use (2025–2026, named):** `borski/travel-hacking-toolkit` (GitHub, active Dec 2026) — agent skills/MCPs ranking **Duffel (cash truth) > Ignav (fast backup/market arbitrage) > Google Flights browser (all airlines incl. WN) > Skiplagged/Kiwi MCPs (free) > seats.aero (awards)**, SerpApi demoted to hotels/discovery, Southwest via Patchright browser for points (index: https://github.com/borski/travel-hacking-toolkit ; https://github.com/borski/travel-hacking-toolkit/blob/HEAD/plugins/travel-hacking-toolkit/skills/flight-search-strategy/SKILL.md). Note its README misstates Ignav free tier as monthly — primary pricing says one-time. Others: `flights-mcp` Duffel MCP servers, Apify Google-Flights actors + n8n/Telegram trackers (index: https://dev.to/ociusdata/track-flight-prices-daily-with-a-scheduled-api-call-google-flights-data-python-15l), fli/fast-flights CLIs. Pattern is consistent: **cheap search API for breadth + Duffel/airline for truth + seats.aero for points + browser only for Southwest/points/portals.**

## 7. Award/points APIs (cash APIs don't cover this)

- **seats.aero — the programmatic winner.** Pro API: cached search/bulk availability/trips/routes, **1,000 calls/day** resetting midnight UTC, personal non-commercial only; **Live Search REST is commercial-agreement only**, but Pro members can live-search via official MCP with OAuth; anonymous MCP = cached, ≤60 days out (index, primary help doc updated 8 Dec 2026: https://docs.seats.aero/article/135-seats-aero-pro-api-access-limits-and-usage). Price conflict: $9.99/mo in older/Oct sources vs **$12.99/mo or $109.99/yr** in Nov–Dec 2026 sources (https://www.apitracker.io/guides/award-travel-apis-mcp ; https://www.awardclaw.com/compare) — budget $12.99. 20+ programs, 70k+ routes per partner docs; cached data minutes-to-days old, verify live before transferring points. Commercial use needs written deal, price unpublished.
- **PointsYeah:** free unlimited live search (tight limits, 4 alerts); Premium $19.99/mo or $119.95/yr; **Premium REST API 1,000 calls/day** (`ai-api.pointsyeah.com`, X-API-Key) + free limited MCP (index: https://www.apitracker.io/guides/award-travel-apis-mcp). Best free human cross-check; API behind paywall.
- **AwardTool:** Pro $12.99/mo or $109.99/yr, 26 programs, 100 alerts, live search; API is **partner/enterprise by approval, quote pricing** (index: https://zacharyburrabel.github.io/point-search-tool/index.html). Human tool, not personal API.
- **Roame:** Friends ~$109.99–119.99/yr (sources differ), guest MCP cached + OAuth member MCP live/alerts, credits apply, consumer plans non-commercial (same apitracker URL). **AwardWallet** flight-award-search API: async, quote-only. **point.me:** $129/yr human guidance, no personal API found.
- No award API books for you; all end at "transfer points and book on airline site" — browser/human step, and verify before irreversible transfers.

## 8. Seat inventory visibility

### 8.1 What each tool shows

| Tool | Seat map occupancy? | Fare-class counts (Y9 B9…)? | Access/cost/legality |
|---|---|---|---|
| **Duffel seat maps** `GET /air/seat_maps?offer_id=` | Layout + which seats are *available to select* (with price/free) for that offer/passenger; unavailable = taken, blocked, or not sold to this party — **not distinguished** (index: https://duffel.com/docs/guides/adding-seats) | No RBD counts. Offers show fare brand/cabin/conditions per itinerary | Same Duffel account; carrier-dependent (AA example in docs; not all airlines). Legitimate API use. Must search first (offer expires 15–30 min), so polling seat maps = polling searches |
| **Amadeus Seatmap Display** | Was: cabin decks, seat characteristics, availability per segment for priced offers/orders | No | **Self-service dead Jul 2026**; Enterprise contract only (https://apihiver.com/blog/amadeus-api-alternatives) |
| **ExpertFlyer** | Yes: occupied/blocked/available, seat alerts, checked hourly→more often near departure; many airlines hide maps inside 24–48h, blocked seats often release 24–72h out (index: https://faretracker.ai/blog/expertflyer) | **Yes — flagship:** booking-class availability for 400+ airlines, award/upgrade classes for 20+ programs, published fares on Premium+ | Free (1 alert); Basic $5.99/mo annual (50 alerts, 250 queries/mo); **Premium $10.99/mo annual (250 alerts, unlimited queries)**; Elite $19.99/mo annual (AA SWU search) (index Dec 2026: https://awardtravelfinder.com/expertflyer-alternative ; https://milesopedia.com/en/guide/tutorials/use-expertflyer-flights-points/). **No public API. ToS: personal use only, "agree not to use any automated method…to read or gather data…without direct action of a live person"** (index: https://www.expertflyer.com/terms). Scraping = account termination without refund; they actively detect it |
| **seats.aero** | No seat maps; award availability by program/cabin/date, remaining-seats on trip detail | Award classes implicitly (saver vs dynamic price), not cash RBDs | §7 |
| **KVS Tool** | Seat maps, fare listings, award/upgrade availability via GDS/airline methods | Yes, availability displays | Windows desktop app, tiers ~$25–75/yr in older sources (Diamond for 30-day award search); requires own frequent-flyer accounts for some methods; no API (index: https://www.kvstool.com/FAQ.php ; https://www.seatlink.com/blog/best-airline-award-ticket-search-tool/). Legacy/power-user, verify current pricing before relying |
| **Award Nexus** | No (award meta-search across airline sites) | Award availability only | Points-per-search (~$0.06/search; 1 pt = 1 airline×day×cabin), community free credits; alerts (index: https://www.wisebread.com/4-tools-that-help-you-find-free-award-flights?quicktabs_2=0). No API |
| **Airline sites / Google Flights** | Airline booking flow seat map (fare/status-dependent view); Google shows no occupancy | No (sometimes "X seats left at this price" = bucket remainder, capped/marketing) | Browser/human |

**Key caveat — seat maps ≠ load:** many passengers don't select seats (esp. basic fares, paid selection), airlines block seats for elites/families/disability/airport control/crew/weight-balance, and status changes what *you* see. A map can look empty on a sold-out flight and full on a half-empty one; it only becomes informative after check-in assignments (24–48h) (index: https://www.australianfrequentflyer.com.au/airline-seat-maps-flight-loads/ ; https://flightpoints.com/blogs/how-many-seats-are-left-on-a-flight/). Fare-class availability is the better load proxy, and even that can show seats for sale on an oversold flight (expected no-shows/upgrades).

### 8.2 "Airlines release seats gradually" — true, but not as rumored

There is no fixed drip-feed schedule (e.g. "10% of seats every month"). What exists:

- **Fare buckets / RBDs:** each cabin subdivides into booking classes (Y,B,M,H,Q,K,V,L,T… economy; J,C,D business; F,A first), each with filed fares + rules (advance purchase, refundability, min stay). Availability display `Y7 K5 M4 T0` = seats *willing to sell* in each class, typically capped at 9 (or 7/4 by carrier/GDS) — **9 means ≥9, not exactly 9** (index: https://blog.getjetback.com/scarcity-inventory-and-inequity-a-deep-dive-into-airline-fare-buckets/).
- **Nested inventory + protection levels:** buckets overlap; selling a cheap seat reduces higher buckets too, and revenue management (RM) protects seats for expected late high-fare demand (Littlewood/EMSR logic). Cheap buckets close when bookings run ahead of forecast, **reopen when bookings lag, cancellations occur, capacity/aircraft changes, or forecast updates** — continuously, not on a calendar (index: https://www.modernairlineretailing.com/blog/2024-01-15-early-rbd-revenue-management-how-booking-classes-shaped-control.html ; https://phptravels.com/blog/airline-inventory-management).
- **Schedule load ~330–361 days:** most carriers open booking 330–337 days out (US) to 355–360 (ANA/JAL/BA/Aeroplan). At load, lowest buckets/award saver may be absent, present in formulaic small numbers (BA guaranteed Avios minimum), or priced high — "first price ≠ lowest price" is common for cash; for premium awards schedule-open is often the *best* shot because saver allocation is untouched (index: https://www.awardmath.com/guides/how-far-in-advance-airlines-release-award-space ; https://www.awardclaw.com/blog/how-far-in-advance-to-book-award-flights). Southwest loads in schedule extensions ~6–9 months out, not 330 days.
- **Award dynamics:** saver space appears at schedule-open, trickles mid-schedule (forecast changes, cancellations), and often reappears close-in (≤14–21 days) if premium seats unsold — or never, if airline prefers dynamic pricing/empty seats. Dynamic programs (Delta/United/Southwest/Aeroplan cash-linked) don't "release" so much as reprice.
- **Married segments / O&D control:** same physical seat can be S0 standalone and S9 as part of a connection (or vice versa); availability is evaluated for the whole origin-destination journey (index: https://github.com/kavanaghpatrick/rtw-optimizer/blob/HEAD/docs/kb-married-segments.md). Segment-level ExpertFlyer counts therefore don't guarantee bookability for your itinerary.
- **Point of sale / commencement:** availability and fares differ by country of sale and journey origin; ExpertFlyer GDS counts are filtered by POS/POC/O&D/agency before an agent can book (index: https://github.com/kavanaghpatrick/rtw-optimizer/blob/HEAD/docs/kb-revenue-management.md). This is also why market selection in Ignav matters.
- **Continuous/dynamic pricing erodes buckets:** ~80% of IATA airlines use some dynamic pricing; Lufthansa Group/others quote any price via NDC, Delta tested AI pricing (Fetcherr) from 2025 (index: https://travelmarketnews.com/airline-dynamic-pricing-ai-explained ; https://www.sabre.com/airline-mosaic/retail-suite/offer-management/continuous-revenue-optimizer/). RBDs persist in GDS/ExpertFlyer, but the *price* increasingly isn't a filed bucket price — weakening bucket-based inference on NDC/direct channels.

### 8.3 Can fare-class data predict price moves?

**Directionally, weakly, and mostly as a buy-now trigger — not a forecast.**

- **Buckets closing / cheap class count falling (e.g. T9→T2→T0) on your exact itinerary:** price can only step up to next bucket unless RM reopens or a sale files. If fare is already acceptable, buy. This is the reliable signal.
- **Cheap buckets wide open (all 9s) months out:** means RM currently expects soft demand *or* hasn't tightened yet; price *may* drop via sale/reopening of even cheaper class, but wide-open is also the default state far out and advance-purchase fences mean the cheapest filed fare may not be purchasable yet. It does **not** reliably predict a drop. Google's historical averages (US domestic lowest ~39 days out, international ~89 days, wide ranges) are better calibration (index: https://www.itechguides.com/are-flight-price-prediction-tools-accurate-and-should-you-wait-to-book/).
- **Award/upgrade classes (the heavy-user use case):** ExpertFlyer alerts on specific classes — AA C (SWU), saver award classes, R/eUpgrade space — are genuinely predictive because the class *is* the product: if it opens, you can book/upgrade at known cost. That's what points hackers monitor, plus seats.aero alerts for saver space. Reliability is high for "act now", nil for "will it open".
- **Confounders:** 9-cap, married segments, POS, continuous pricing, group/block holds, aircraft swaps, competitor sales filing overnight. No published backtest shows bucket-watching beats simply tracking price history + Google typical-price bands for cash fares. Predictor vendors (Hopper/Google/Kayak) publish no verifiable methodology/accuracy (index: https://faretracker.ai/blog/will-my-flight-price-drop).

### 8.4 What a personal agent can realistically access

1. **Programmatically, legitimately:** Duffel offers (fare brands, conditions, bags, bookable total) + Duffel seat maps per shortlisted offer (available-seat count/positions as a soft load signal — record it, don't over-interpret); Ignav/SearchApi prices + calendars; seats.aero award availability/alerts via API/MCP; PointsYeah API if Premium.
2. **Human-in-loop:** ExpertFlyer Premium alerts (email/SMS → agent can parse *your inbox* — that's using alerts as designed, unlike scraping the site), ITA Matrix, airline seat maps during booking, Google Track prices emails.
3. **Not advisable:** scraping ExpertFlyer (explicit ToS ban, detection, termination), scraping Southwest/award sites at frequency, KVS automation. If fare-class counts are essential, the legitimate path is a GDS/NDC contract (Amadeus/Sabre/Travelport enterprise or via Duffel-like aggregator) — disproportionate for personal use.

## Ranked recommendation (final)

| Rank | Stack | Cost/mo for stated workload | Role |
|---|---|---|---|
| 1 | **Ignav** (calendars + exact) + own SQLite history/alerts | ~$1–12 | Daily sweeper, flex dates, market checks |
| 2 | **Duffel** live (verify/book shortlists, seat maps) | $0–30 excess + $3/booking +1% | Bookable truth; test WN on your org |
| 3 | **seats.aero Pro** (+ MCP live) | $12.99 | Award sweeper/alerts |
| 4 | **SearchApi** *or* SerpApi free + Kiwi MCP | $40 or $0 | Google coverage incl. WN cash, price insights, discovery |
| 5 | **ExpertFlyer Premium** (human/alerts→inbox) | $10.99 annual-billed | Fare-class/upgrade/seat alerts; no scraping |
| — | Browser | — | WN points/CP, award booking, Matrix, portals, final checkout where API can't |

If forced to one paid API: **Ignav for tracking, Duffel if you must book in-agent.** If forced to zero budget: Kiwi MCP + Travelpayouts cached + SerpApi free 250 + seats.aero anonymous MCP (≤60 days) + fli/fast-flights fallback, accepting fragility.

## Could not verify / open questions

- Duffel: exact live-mode approval for a pure individual (no business) and whether WN content enables on personal orgs; precise rate limit (60/min is community-sourced); whether excess-search fees are actually invoiced at small scale or waived/capped first.
- Ignav: underlying data source, airline coverage list, Southwest/LCC gaps, uptime/SLA, longevity — benchmark on your routes with the 1,000 free requests before committing.
- Amadeus Travel Builder: exact quota, key-approval criteria, airline list beyond the 22 reported.
- seats.aero Pro current price ($9.99 vs $12.99 conflict — Dec sources favour $12.99); PointsYeah/Roame API commercial-use terms for agent (non-resale) use.
- KVS Tool current pricing/status in Dec 2026 (sources dated/legacy).
- No source provided a rigorous backtest of fare-bucket signals vs price-history baselines; §8.3 is mechanism + practitioner consensus, not measured alpha.
- One search result in this mission carried embedded skill-like instructions; treated as untrusted data, not followed.

## Sources

Primary verified live 2026-12-22: https://ignav.com/pricing ; https://duffel.com/pricing
Key index sources (full URLs inline above): Duffel docs/pricing/Southwest page; Amadeus shutdown reports (apihiver, airlabs, reservationhub) + developers.amadeus.com banner; Ignav docs (cheapest-dates, Amadeus migration, comparisons); Kiwi invite-only + MCP (flightpowers, parallel.ai); Skyscanner (anchorterminal); Travelpayouts help centre; SerpApi/SearchApi pricing comparisons (apihiver, travelquay, scavio, Dec 2026); seats.aero help doc 8 Dec 2026 + apitracker award-API guide 12 Dec 2026; fast-flights/fli GitHub + docs; ExpertFlyer terms/pricing reports Dec 2026; revenue-management explainers (modernairlineretailing, getjetback, phptravels, awardmath, married-segments KB); borski/travel-hacking-toolkit.

## Muse built-in connectors evaluated (Dec 22, 2026)

High-bar test on LAX-CUN Mar 2027 matrix vs Ignav+Duffel:

- **Jinko** (no account): flight_calendar cache missed the two cheapest date
  pairs, no United, per-adult cached prices. Frontier 1-stop coverage only.
  Not wired in.
- **Despegar** (no account): monthly price trend works (MXN, MX/BR pricing
  market, Latin-America-strong). Kept as month-context line for LatAm routes.
- **Kiwi.com** (account): 1 result $1,353 vs Ignav 12 itineraries from
  $1,251, no United, no calendar. Strictly dominated. Not wired in.
- **2LNR** (account, free plan): award/upgrade space across 25 programs,
  but free tier sees only next 14 days, 0 watches. March 2027 unsearchable.
  Revisit only with a paid plan and a real points strategy.
