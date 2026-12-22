#!/usr/bin/env python3
"""Programmatic flight matrix search + fare tracking.

Sources:
  - Duffel CLI (/opt/hatch/bin/duffel): bookable offers, fare brands, seat maps.
    Batched: up to 3 origins x 3 destinations, flex-days, 2 cabins per call (<=12 searches).
  - Ignav REST (https://ignav.com/api): cheap indicative sweeper incl. cheapest-dates
    calendar (<=31 dates/request). Needs IGNAV_API_KEY env. $2/1k after 1k free.

Every sweep is logged to SQLite (history.db) for price-history / drop detection.

Usage:
  flight_matrix.py sweep --spec spec.json [--source duffel|ignav|both] [--dry-run]
  flight_matrix.py history --route LAX-CUN [--days 30]
  flight_matrix.py drops [--pct 10] [--amount 50]

Spec JSON:
{
  "name": "cancun-march-2027",
  "origins": ["LAX","LGB","SNA"],
  "destinations": ["CUN"],
  "depart": {"from":"2027-03-04","to":"2027-03-07"},
  "trip_lengths": [3,4],            // nights; or "return": {"from":..,"to":..}
  "adults": 2, "cabin": "economy",   // or ["economy","premium_economy"]
  "max_connections": 0,
  "depart_window": "21:00-23:59",    // optional local HH:MM-HH:MM
  "return_window": "15:00-20:00",
  "airlines": ["UA","AA"],           // optional
  "max_price": 1600                  // optional, whole party
}
"""
import argparse, itertools, json, os, sqlite3, subprocess, sys, urllib.request
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("FLIGHT_MATRIX_HOME", Path.home() / ".flight-matrix"))
ROOT.mkdir(parents=True, exist_ok=True)
DB = ROOT / "history.db"
DUFFEL = os.environ.get("DUFFEL_CLI", "/opt/hatch/bin/duffel")

def daterange(a, b):
    d, out = date.fromisoformat(a), []
    while d <= date.fromisoformat(b):
        out.append(d); d += timedelta(days=1)
    return out

def combos(spec):
    deps = daterange(spec["depart"]["from"], spec["depart"]["to"])
    pairs = []
    if "trip_lengths" in spec:
        for dep in deps:
            for n in spec["trip_lengths"]:
                pairs.append((dep, dep + timedelta(days=n)))
    elif "return" in spec:
        for dep in deps:
            for ret in daterange(spec["return"]["from"], spec["return"]["to"]):
                if ret > dep: pairs.append((dep, ret))
    else:
        pairs = [(d, None) for d in deps]
    return pairs

def db():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS observations(
      ts TEXT, spec TEXT, source TEXT, origin TEXT, destination TEXT,
      depart TEXT, return_date TEXT, cabin TEXT, adults INT,
      price REAL, currency TEXT, airline TEXT, flights TEXT,
      depart_time TEXT, arrive_time TEXT, return_depart_time TEXT,
      stops INT, fare_brand TEXT, offer_ref TEXT)""")
    return c

def log_rows(spec_name, source, rows):
    c = db()
    ts = datetime.now(timezone.utc).isoformat()
    for r in rows:
        c.execute("INSERT INTO observations VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ts, spec_name, source, r.get("origin"), r.get("destination"),
             r.get("depart"), r.get("return"), r.get("cabin"), r.get("adults"),
             r.get("price"), r.get("currency","USD"), r.get("airline"),
             r.get("flights"), r.get("depart_time"), r.get("arrive_time"),
             r.get("return_depart_time"), r.get("stops"), r.get("fare_brand"),
             r.get("offer_ref")))
    c.commit(); c.close()

# ---------- Duffel ----------
def duffel_sweep(spec, dry=False):
    """Batch by trip length: one call per (length) using flex-days over depart window,
    all origins/destinations/cabins in parallel (CLI caps at 12 searches/call)."""
    pairs = combos(spec)
    lengths = sorted({(r-d).days for d, r in pairs if r}) or [None]
    deps = [d for d, _ in pairs]
    mid = deps[len(deps)//2]
    flex = max((mid - deps[0]).days, (deps[-1] - mid).days)
    cabins = spec.get("cabin", "economy")
    if isinstance(cabins, list): cabins = ",".join(cabins[:2])
    rows, calls = [], []
    for n in lengths:
        cmd = [DUFFEL, "search",
               "--origin", ",".join(spec["origins"][:3]),
               "--destination", ",".join(spec["destinations"][:3]),
               "--departure-date", mid.isoformat(),
               "--flex-days", str(min(flex, 3)),
               "--adults", str(spec.get("adults", 1)),
               "--cabin", cabins,
               "--limit", "300", "--compact"]
        if n: cmd += ["--return-date", (mid + timedelta(days=n)).isoformat()]
        if spec.get("max_connections") is not None:
            cmd += ["--max-connections", str(spec["max_connections"])]
        for flag, key in [("--depart-window","depart_window"),
                          ("--return-window","return_window"),
                          ("--arrive-window","arrive_window"),
                          ("--return-arrive-window","return_arrive_window")]:
            if spec.get(key): cmd += [flag, spec[key]]
        if spec.get("airlines"): cmd += ["--airlines", ",".join(spec["airlines"])]
        if spec.get("max_price"): cmd += ["--max-price", str(spec["max_price"])]
        calls.append(cmd)
        if dry: continue
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if out.returncode != 0:
            print(f"duffel call failed ({n}n): {out.stderr[-500:]}", file=sys.stderr); continue
        data = json.loads(out.stdout)
        rows += parse_duffel(data, spec)
    return rows, calls

def parse_duffel(data, spec):
    rows = []
    searches = data.get("searches") or [{"result": data}]
    for s in searches:
        res = s.get("result", s)
        for offer in res.get("offers", []):
            try: rows.append(duffel_offer_row(offer, spec))
            except Exception: continue
    return rows

def duffel_offer_row(o, spec):
    # Compact CLI shape: price/currency/airline, slices[] with from/to/depart/arrive,
    # segments[] with flight/departing_at/arriving_at/from/to.
    slices = o.get("slices", [])
    def seg(s): return s.get("segments", [{}])[0] if s else {}
    def lastseg(s): return s.get("segments", [{}])[-1] if s else {}
    out_s = slices[0] if slices else {}
    ret_s = slices[1] if len(slices) > 1 else {}
    flights = "+".join(g.get("flight", "") for s in slices for g in s.get("segments", []))
    return {
        "origin": out_s.get("from") or seg(out_s).get("from"),
        "destination": out_s.get("to") or lastseg(out_s).get("to"),
        "depart": (seg(out_s).get("departing_at") or "")[:10],
        "return": (seg(ret_s).get("departing_at") or "")[:10] or None,
        "cabin": out_s.get("cabin") or "economy",
        "adults": spec.get("adults", 1),
        "price": float(o.get("price") or o["total_amount"]),
        "currency": o.get("currency") or o.get("total_currency", "USD"),
        "airline": o.get("airline") or o.get("owner", {}).get("name"),
        "flights": flights,
        "depart_time": seg(out_s).get("departing_at"),
        "arrive_time": lastseg(out_s).get("arriving_at"),
        "return_depart_time": seg(ret_s).get("departing_at"),
        "stops": out_s.get("stops", max(len(out_s.get("segments", [])) - 1, 0)),
        "fare_brand": out_s.get("fare_brand") or out_s.get("fare_brand_name"),
        "offer_ref": o.get("id"),
    }

# ---------- Ignav ----------
IGNAV_HELPER = os.environ.get("IGNAV_HELPER", os.path.expanduser(
    "~/workspace/custom-connectors/custom.ignav/bin/ignav.py"))

def ignav_post(endpoint, body):
    """Ignav REST via IGNAV_API_KEY env, or a Muse connector helper if present."""
    key = os.environ.get("IGNAV_API_KEY")
    if key:
        req = urllib.request.Request(f"https://ignav.com/api/{endpoint}",
            data=json.dumps(body).encode(),
            headers={"X-Api-Key": key, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    if os.path.exists(IGNAV_HELPER):
        out = subprocess.run(["python3", IGNAV_HELPER, endpoint, json.dumps(body)],
                             capture_output=True, text=True, timeout=120)
        if out.returncode != 0:
            raise RuntimeError(out.stderr[-400:])
        return json.loads(out.stdout)
    raise RuntimeError("Set IGNAV_API_KEY (free at ignav.com) or IGNAV_HELPER")

def ignav_sweep(spec, dry=False):
    """Cheapest-dates calendar per route/length: <=31 dates in one request.
    Credential from IGNAV_API_KEY env or a connector helper."""
    rows, calls = [], []
    # Ignav caps cheapest-dates at 31 departure dates per request (HTTP 400
    # beyond that), so chunk wide windows into <=31-day slices.
    start = date.fromisoformat(spec["depart"]["from"])
    end = date.fromisoformat(spec["depart"]["to"])
    windows = []
    cur = start
    while cur <= end:
        w_end = min(cur + timedelta(days=30), end)
        windows.append((cur.isoformat(), w_end.isoformat()))
        cur = w_end + timedelta(days=1)
    for o, d in itertools.product(spec["origins"], spec["destinations"]):
     for w_from, w_to in windows:
        for n in (spec.get("trip_lengths") or [None]):
            body = {"origin": o, "destination": d,
                    "departure_date_range": {"start": w_from, "end": w_to},
                    "adults": spec.get("adults", 1)}
            if n: body["stay_days"] = n
            if spec.get("max_connections") is not None:
                body["max_stops"] = spec["max_connections"]
            cabin = spec.get("cabin", "economy")
            if isinstance(cabin, str) and cabin != "economy":
                body["cabin_class"] = cabin
            calls.append(("POST /api/fares/cheapest-dates", body))
            if dry: continue
            try:
                data = ignav_post("fares/cheapest-dates", body)
            except Exception as e:
                print(f"ignav call failed {o}-{d}: {e}", file=sys.stderr); continue
            for item in data.get("dates", []):
                price = item.get("price") or {}
                rows.append({"origin": o, "destination": d,
                             "depart": item.get("departure_date"),
                             "return": item.get("return_date"),
                             "cabin": cabin if isinstance(cabin, str) else "economy",
                             "adults": spec.get("adults", 1),
                             "price": price.get("amount") if isinstance(price, dict) else price,
                             "currency": price.get("currency", "USD") if isinstance(price, dict) else "USD",
                             "airline": None, "flights": None, "depart_time": None,
                             "arrive_time": None, "return_depart_time": None,
                             "stops": None, "fare_brand": None, "offer_ref": None})
    return rows, calls

def ignav_exact(spec, depart, ret):
    """Exact round-trip itineraries for one date pair (flight-level detail)."""
    body = {"origin": spec["origins"][0], "destination": spec["destinations"][0],
            "departure_date": depart, "adults": spec.get("adults", 1)}
    if ret: body["return_date"] = ret
    if spec.get("max_connections") is not None:
        body["max_stops"] = spec["max_connections"]
    return ignav_post("fares/round-trip" if ret else "fares/one-way", body)

def summarize(rows, spec):
    rows = [r for r in rows if r.get("price")]
    rows.sort(key=lambda r: r["price"])
    print(f"\n{len(rows)} offers | {spec.get('name','sweep')} | party of {spec.get('adults',1)}")
    seen = set()
    for r in rows:
        k = (r["origin"], r["destination"], r["depart"], r["return"], r["flights"])
        if k in seen: continue
        seen.add(k)
        print(f"  ${r['price']:>8.2f}  {r['origin']}->{r['destination']}  "
              f"{r['depart']}..{r['return'] or '-'}  {r.get('airline') or ''} "
              f"{r.get('flights') or ''}  dep {(r.get('depart_time') or '')[11:16]} "
              f"arr {(r.get('arrive_time') or '')[11:16]}  "
              f"ret-dep {(r.get('return_depart_time') or '')[11:16]}  "
              f"{r.get('fare_brand') or ''}")
        if len(seen) >= 25: break
    return rows

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sweep"); s.add_argument("--spec", required=True)
    s.add_argument("--source", default="both", choices=["duffel", "ignav", "both"])
    s.add_argument("--dry-run", action="store_true")
    h = sub.add_parser("history"); h.add_argument("--route", required=True); h.add_argument("--days", type=int, default=30)
    d = sub.add_parser("drops"); d.add_argument("--pct", type=float, default=10); d.add_argument("--amount", type=float, default=50)
    e = sub.add_parser("exact"); e.add_argument("--spec", required=True)
    e.add_argument("--depart", required=True); e.add_argument("--return", dest="ret")
    e.add_argument("--links", action="store_true", help="fetch booking links for the cheapest itinerary")
    e.add_argument("--limit", type=int, default=10)
    a = ap.parse_args()

    if a.cmd == "sweep":
        spec = json.loads(Path(a.spec).read_text())
        pairs = combos(spec)
        print(f"Matrix: {len(spec['origins'])} origins x {len(spec['destinations'])} dests x "
              f"{len(pairs)} date pairs = {len(spec['origins'])*len(spec['destinations'])*len(pairs)} combos")
        all_rows = []
        if a.source in ("duffel", "both"):
            rows, calls = duffel_sweep(spec, a.dry_run)
            print(f"Duffel: {len(calls)} batched call(s)")
            for c in calls: print("  " + " ".join(c))
            if rows: log_rows(spec.get("name", "sweep"), "duffel", rows)
            all_rows += rows
        if a.source in ("ignav", "both"):
            rows, calls = ignav_sweep(spec, a.dry_run)
            print(f"Ignav: {len(calls)} calendar call(s)")
            if rows: log_rows(spec.get("name", "sweep"), "ignav", rows)
            all_rows += rows
        if all_rows: summarize(all_rows, spec)
    elif a.cmd == "history":
        o, d = a.route.split("-")
        c = db()
        for row in c.execute("""SELECT date(ts), depart, return_date, MIN(price), airline, flights
            FROM observations WHERE origin=? AND destination=? AND ts > datetime('now', ?)
            GROUP BY date(ts), depart, return_date ORDER BY depart, date(ts)""",
            (o, d, f"-{a.days} days")):
            print(row)
    elif a.cmd == "exact":
        spec = json.loads(Path(a.spec).read_text())
        r = ignav_exact(spec, a.depart, a.ret)
        its = sorted(r.get("itineraries", []), key=lambda x: x["price"]["amount"])
        log_rows(spec.get("name", "exact"), "ignav-exact", [{
            "origin": spec["origins"][0], "destination": spec["destinations"][0],
            "depart": a.depart, "return": a.ret, "cabin": spec.get("cabin"),
            "adults": spec.get("adults", 1), "price": i["price"]["amount"],
            "currency": i["price"].get("currency", "USD"),
            "airline": i["outbound"]["carrier"],
            "flights": "+".join(s["marketing_carrier_code"] + s["flight_number"]
                                 for s in i["outbound"]["segments"]),
            "depart_time": i["outbound"]["segments"][0]["departure_time_local"][11:16],
            "arrive_time": i["outbound"]["segments"][-1]["arrival_time_local"][11:16],
            "return_depart_time": (i["inbound"]["segments"][0]["departure_time_local"][11:16]
                                   if i.get("inbound") else None),
            "stops": len(i["outbound"]["segments"]) - 1,
            "offer_ref": i.get("ignav_id")} for i in its])
        print(f"{len(its)} itineraries | {spec['origins'][0]}->{spec['destinations'][0]} "
              f"{a.depart}..{a.ret or 'one-way'} | party of {spec.get('adults', 1)}")
        for i in its[:a.limit]:
            o = i["outbound"]; seg = o["segments"]
            line = (f"  ${i['price']['amount']:>8.2f}  {o['carrier']}  "
                    f"{seg[0]['departure_time_local'][11:16]}->{seg[-1]['arrival_time_local'][11:16]}")
            if i.get("inbound"):
                b = i["inbound"]; bseg = b["segments"]
                line += (f"  | ret {b['carrier']} "
                         f"{bseg[0]['departure_time_local'][11:16]}->{bseg[-1]['arrival_time_local'][11:16]}")
            print(line)
        if a.links and its:
            links = ignav_post("fares/booking-links", {"ignav_id": its[0]["ignav_id"]})
            for opt in links.get("booking_options", []):
                for lk in opt.get("links", []):
                    print(f"  book: {lk['provider_name']} {lk.get('fare_name','')} "
                          f"${lk['price']['amount']:.2f} {lk['url']}")
    elif a.cmd == "drops":
        c = db()
        for row in c.execute("""SELECT origin, destination, depart, return_date,
            MIN(price), MAX(price) FROM observations
            GROUP BY origin, destination, depart, return_date
            HAVING MAX(price)-MIN(price) >= ?""", (a.amount,)):
            print(row)

if __name__ == "__main__":
    main()
