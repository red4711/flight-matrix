import contextlib
import io
import unittest
from datetime import date
from unittest import mock

from flight_matrix import cli


class TestDaterange(unittest.TestCase):
    def test_single_day_range(self):
        self.assertEqual(cli.daterange("2027-03-04", "2027-03-04"), [date(2027, 3, 4)])

    def test_multi_day_inclusive(self):
        self.assertEqual(
            cli.daterange("2027-03-04", "2027-03-07"),
            [
                date(2027, 3, 4),
                date(2027, 3, 5),
                date(2027, 3, 6),
                date(2027, 3, 7),
            ],
        )

    def test_empty_when_start_after_end(self):
        self.assertEqual(cli.daterange("2027-03-08", "2027-03-04"), [])

    def test_crosses_month_and_year_boundary(self):
        self.assertEqual(
            cli.daterange("2026-12-30", "2027-01-02"),
            [
                date(2026, 12, 30),
                date(2026, 12, 31),
                date(2027, 1, 1),
                date(2027, 1, 2),
            ],
        )

    def test_leap_year_and_non_leap_year(self):
        self.assertEqual(
            cli.daterange("2024-02-28", "2024-03-01"),
            [date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1)],
        )
        self.assertEqual(
            cli.daterange("2025-02-28", "2025-03-01"),
            [date(2025, 2, 28), date(2025, 3, 1)],
        )

    def test_invalid_iso_raises_value_error(self):
        with self.assertRaises(ValueError):
            cli.daterange("2027-02-30", "2027-03-01")
        with self.assertRaises(ValueError):
            cli.daterange("2027-03-01", "not-a-date")


class TestCombos(unittest.TestCase):
    def test_trip_lengths_single_day_single_length(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-04"},
            "trip_lengths": [3],
        }
        self.assertEqual(cli.combos(spec), [(date(2027, 3, 4), date(2027, 3, 7))])

    def test_trip_lengths_multiple_days_and_lengths(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-06"},
            "trip_lengths": [3, 4],
        }
        self.assertEqual(
            cli.combos(spec),
            [
                (date(2027, 3, 4), date(2027, 3, 7)),
                (date(2027, 3, 4), date(2027, 3, 8)),
                (date(2027, 3, 5), date(2027, 3, 8)),
                (date(2027, 3, 5), date(2027, 3, 9)),
                (date(2027, 3, 6), date(2027, 3, 9)),
                (date(2027, 3, 6), date(2027, 3, 10)),
            ],
        )

    def test_trip_lengths_empty_list(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-06"},
            "trip_lengths": [],
        }
        self.assertEqual(cli.combos(spec), [])

    def test_return_window_excludes_ret_lte_dep(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-06"},
            "return": {"from": "2027-03-03", "to": "2027-03-07"},
        }
        pairs = cli.combos(spec)
        # Every pair must strictly satisfy ret > dep.
        self.assertTrue(all(ret > dep for dep, ret in pairs))
        self.assertEqual(
            pairs,
            [
                # dep 03-04 excludes 03-03 and 03-04
                (date(2027, 3, 4), date(2027, 3, 5)),
                (date(2027, 3, 4), date(2027, 3, 6)),
                (date(2027, 3, 4), date(2027, 3, 7)),
                # dep 03-05 excludes 03-03, 03-04, 03-05
                (date(2027, 3, 5), date(2027, 3, 6)),
                (date(2027, 3, 5), date(2027, 3, 7)),
                # dep 03-06 excludes 03-03..03-06
                (date(2027, 3, 6), date(2027, 3, 7)),
            ],
        )

    def test_return_window_all_lte_dep_returns_empty(self):
        spec = {
            "depart": {"from": "2027-03-05", "to": "2027-03-07"},
            "return": {"from": "2027-03-01", "to": "2027-03-05"},
        }
        self.assertEqual(cli.combos(spec), [])

    def test_return_window_disjoint_future_dates(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-05"},
            "return": {"from": "2027-03-10", "to": "2027-03-11"},
        }
        self.assertEqual(
            cli.combos(spec),
            [
                (date(2027, 3, 4), date(2027, 3, 10)),
                (date(2027, 3, 4), date(2027, 3, 11)),
                (date(2027, 3, 5), date(2027, 3, 10)),
                (date(2027, 3, 5), date(2027, 3, 11)),
            ],
        )

    def test_one_way_single_day(self):
        spec = {"depart": {"from": "2027-03-04", "to": "2027-03-04"}}
        self.assertEqual(cli.combos(spec), [(date(2027, 3, 4), None)])

    def test_one_way_multiple_days(self):
        spec = {"depart": {"from": "2027-03-04", "to": "2027-03-06"}}
        self.assertEqual(
            cli.combos(spec),
            [
                (date(2027, 3, 4), None),
                (date(2027, 3, 5), None),
                (date(2027, 3, 6), None),
            ],
        )

    def test_trip_lengths_takes_precedence_over_return(self):
        spec = {
            "depart": {"from": "2027-03-04", "to": "2027-03-04"},
            "trip_lengths": [2],
            "return": {"from": "2027-03-10", "to": "2027-03-12"},
        }
        self.assertEqual(cli.combos(spec), [(date(2027, 3, 4), date(2027, 3, 6))])

    def test_empty_depart_range_returns_empty(self):
        for extra in ({}, {"trip_lengths": [3]}, {"return": {"from": "2027-03-10", "to": "2027-03-12"}}):
            spec = {"depart": {"from": "2027-03-08", "to": "2027-03-04"}, **extra}
            self.assertEqual(cli.combos(spec), [])


class TestDuffelOfferRow(unittest.TestCase):
    def test_compact_round_trip_shape(self):
        offer = {
            "id": "off_123",
            "price": "842.50",
            "currency": "USD",
            "airline": "United Airlines",
            "slices": [
                {
                    "from": "LAX",
                    "to": "CUN",
                    "cabin": "premium_economy",
                    "stops": 0,
                    "fare_brand": "Economy Plus",
                    "segments": [
                        {
                            "flight": "UA101",
                            "from": "LAX",
                            "to": "CUN",
                            "departing_at": "2027-03-04T08:15:00",
                            "arriving_at": "2027-03-04T15:50:00",
                        }
                    ],
                },
                {
                    "from": "CUN",
                    "to": "LAX",
                    "segments": [
                        {
                            "flight": "UA102",
                            "from": "CUN",
                            "to": "LAX",
                            "departing_at": "2027-03-08T17:05:00",
                            "arriving_at": "2027-03-08T19:45:00",
                        }
                    ],
                },
            ],
        }
        row = cli.duffel_offer_row(offer, {"adults": 2})
        self.assertEqual(
            row,
            {
                "origin": "LAX",
                "destination": "CUN",
                "depart": "2027-03-04",
                "return": "2027-03-08",
                "cabin": "premium_economy",
                "adults": 2,
                "price": 842.5,
                "currency": "USD",
                "airline": "United Airlines",
                "flights": "UA101+UA102",
                "depart_time": "2027-03-04T08:15:00",
                "arrive_time": "2027-03-04T15:50:00",
                "return_depart_time": "2027-03-08T17:05:00",
                "stops": 0,
                "fare_brand": "Economy Plus",
                "offer_ref": "off_123",
            },
        )

    def test_raw_duffel_api_fallback_fields_and_connections(self):
        offer = {
            "id": "off_raw",
            "total_amount": "1234.00",
            "total_currency": "EUR",
            "owner": {"name": "American Airlines"},
            "slices": [
                {
                    "fare_brand_name": "Main Cabin",
                    "segments": [
                        {
                            "flight": "AA200",
                            "from": "SNA",
                            "to": "DFW",
                            "departing_at": "2027-03-04T06:00:00",
                            "arriving_at": "2027-03-04T11:00:00",
                        },
                        {
                            "flight": "AA201",
                            "from": "DFW",
                            "to": "CUN",
                            "departing_at": "2027-03-04T12:30:00",
                            "arriving_at": "2027-03-04T16:15:00",
                        },
                    ],
                }
            ],
        }
        row = cli.duffel_offer_row(offer, {})
        self.assertEqual(row["origin"], "SNA")
        self.assertEqual(row["destination"], "CUN")
        self.assertEqual(row["depart"], "2027-03-04")
        self.assertIsNone(row["return"])
        self.assertIsNone(row["return_depart_time"])
        self.assertEqual(row["cabin"], "economy")
        self.assertEqual(row["adults"], 1)
        self.assertEqual(row["price"], 1234.0)
        self.assertEqual(row["currency"], "EUR")
        self.assertEqual(row["airline"], "American Airlines")
        self.assertEqual(row["flights"], "AA200+AA201")
        self.assertEqual(row["depart_time"], "2027-03-04T06:00:00")
        self.assertEqual(row["arrive_time"], "2027-03-04T16:15:00")
        self.assertEqual(row["stops"], 1)
        self.assertEqual(row["fare_brand"], "Main Cabin")
        self.assertEqual(row["offer_ref"], "off_raw")

    def test_defaults_when_slices_empty(self):
        row = cli.duffel_offer_row({"price": 199}, {})
        self.assertEqual(row["price"], 199.0)
        self.assertEqual(row["currency"], "USD")
        self.assertEqual(row["cabin"], "economy")
        self.assertEqual(row["adults"], 1)
        self.assertEqual(row["depart"], "")
        self.assertIsNone(row["return"])
        self.assertEqual(row["flights"], "")
        self.assertEqual(row["stops"], 0)
        self.assertIsNone(row["origin"])
        self.assertIsNone(row["destination"])

    def test_missing_price_raises_key_error(self):
        with self.assertRaises(KeyError):
            cli.duffel_offer_row({"id": "no_price"}, {})


class TestParseDuffel(unittest.TestCase):
    def test_batched_searches_with_and_without_result_wrapper(self):
        data = {
            "searches": [
                {
                    "result": {
                        "offers": [
                            {
                                "id": "o1",
                                "price": 300,
                                "slices": [
                                    {
                                        "from": "LAX",
                                        "to": "CUN",
                                        "segments": [
                                            {"flight": "UA1", "departing_at": "2027-03-04T09:00:00"}
                                        ],
                                    }
                                ],
                            }
                        ]
                    }
                },
                {
                    "offers": [
                        {
                            "id": "o2",
                            "price": 350,
                            "slices": [
                                {
                                    "from": "SNA",
                                    "to": "CUN",
                                    "segments": [
                                        {"flight": "AA2", "departing_at": "2027-03-05T10:00:00"}
                                    ],
                                }
                            ],
                        }
                    ]
                },
            ]
        }
        rows = cli.parse_duffel(data, {"adults": 2})
        self.assertEqual([r["offer_ref"] for r in rows], ["o1", "o2"])
        self.assertEqual([r["origin"] for r in rows], ["LAX", "SNA"])
        self.assertTrue(all(r["adults"] == 2 for r in rows))

    def test_single_search_top_level_offers(self):
        data = {"offers": [{"id": "solo", "price": 410, "slices": []}]}
        rows = cli.parse_duffel(data, {})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["offer_ref"], "solo")
        self.assertEqual(rows[0]["price"], 410.0)

    def test_skips_malformed_offers_and_keeps_valid(self):
        data = {
            "offers": [
                {"id": "bad_no_price"},
                {"id": "bad_price_type", "price": "not-a-number"},
                {"id": "good", "price": "250.25", "slices": []},
            ]
        }
        rows = cli.parse_duffel(data, {})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["offer_ref"], "good")
        self.assertEqual(rows[0]["price"], 250.25)

    def test_empty_data_returns_empty_list(self):
        self.assertEqual(cli.parse_duffel({}, {}), [])
        self.assertEqual(cli.parse_duffel({"searches": []}, {}), [])


class TestSummarize(unittest.TestCase):
    def _row(self, price, origin="LAX", destination="CUN", depart="2027-03-04",
             ret="2027-03-07", flights="UA101+UA102", airline="UA",
             depart_time="2027-03-04T08:15:00", arrive_time="2027-03-04T15:50:00",
             return_depart_time="2027-03-07T17:05:00", fare_brand="Main"):
        return {
            "origin": origin,
            "destination": destination,
            "depart": depart,
            "return": ret,
            "price": price,
            "flights": flights,
            "airline": airline,
            "depart_time": depart_time,
            "arrive_time": arrive_time,
            "return_depart_time": return_depart_time,
            "fare_brand": fare_brand,
        }

    def test_filters_missing_none_zero_prices_and_sorts_without_mutating_input(self):
        raw = [
            self._row(500.0, flights="UA2"),
            self._row(None, flights="UA_NONE"),
            self._row(0, flights="UA_ZERO"),
            {"origin": "LAX", "destination": "CUN", "depart": "2027-03-04", "return": None, "flights": "UA_MISSING"},
            self._row(320.5, flights="UA1"),
        ]
        original_order = list(raw)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = cli.summarize(raw, {"name": "cancun", "adults": 2})

        self.assertEqual(raw, original_order)
        self.assertEqual([r["price"] for r in result], [320.5, 500.0])
        out = buf.getvalue()
        self.assertIn("2 offers | cancun | party of 2", out)
        self.assertIn("$  320.50  LAX->CUN  2027-03-04..2027-03-07", out)
        self.assertIn("dep 08:15 arr 15:50  ret-dep 17:05  Main", out)

    def test_deduplicates_printed_rows_keeping_cheapest(self):
        rows = [
            self._row(600.0, flights="UA101"),
            self._row(450.0, flights="UA101"),
            self._row(520.0, flights="AA202"),
        ]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = cli.summarize(rows, {})

        # All priced rows are returned sorted; printed lines deduplicate by itinerary key.
        self.assertEqual([r["price"] for r in result], [450.0, 520.0, 600.0])
        lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
        self.assertEqual(lines[0], "3 offers | sweep | party of 1")
        self.assertEqual(len(lines), 3)  # header + 2 unique itineraries
        self.assertIn("450.00", lines[1])
        self.assertIn("520.00", lines[2])
        self.assertNotIn("600.00", buf.getvalue())

    def test_one_way_and_missing_optional_fields_formatting(self):
        rows = [
            {
                "origin": "LAX",
                "destination": "CUN",
                "depart": "2027-03-04",
                "return": None,
                "price": 199.0,
                "flights": None,
            }
        ]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = cli.summarize(rows, {"name": "one-way"})

        self.assertEqual(len(result), 1)
        out = buf.getvalue()
        self.assertIn("2027-03-04..-", out)
        self.assertIn("$  199.00", out)

    def test_caps_printed_output_at_25_unique_rows(self):
        rows = [self._row(100.0 + i, flights=f"FL{i}") for i in range(30)]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = cli.summarize(rows, {"name": "many"})

        self.assertEqual(len(result), 30)
        lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
        self.assertEqual(lines[0], "30 offers | many | party of 1")
        self.assertEqual(len(lines) - 1, 25)
        self.assertIn("FL0", lines[1])
        self.assertIn("FL24", lines[25])
        self.assertNotIn("FL25", buf.getvalue())

    def test_empty_rows_prints_zero_offers(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            result = cli.summarize([], {"name": "empty", "adults": 3})

        self.assertEqual(result, [])
        self.assertIn("0 offers | empty | party of 3", buf.getvalue())


class TestDryRunSweepPlanning(unittest.TestCase):
    def test_duffel_sweep_dry_run_batches_and_caps_parameters(self):
        spec = {
            "origins": ["LAX", "LGB", "SNA", "BUR"],
            "destinations": ["CUN", "SJD", "PVR", "MEX"],
            "depart": {"from": "2027-03-01", "to": "2027-03-11"},
            "trip_lengths": [3, 5],
            "adults": 2,
            "cabin": ["economy", "premium_economy", "business"],
            "max_connections": 0,
            "depart_window": "08:00-12:00",
            "return_window": "15:00-20:00",
            "arrive_window": "14:00-18:00",
            "return_arrive_window": "19:00-23:00",
            "airlines": ["UA", "AA"],
            "max_price": 1600,
        }
        with mock.patch.object(cli.subprocess, "run", side_effect=AssertionError("must not call Duffel")):
            rows, calls = cli.duffel_sweep(spec, dry=True)

        self.assertEqual(rows, [])
        self.assertEqual(len(calls), 2)
        first, second = calls
        # Origins/destinations capped at 3, cabins capped at 2, flex-days capped at 3.
        self.assertIn("LAX,LGB,SNA", first)
        self.assertNotIn("BUR", " ".join(first))
        self.assertIn("CUN,SJD,PVR", first)
        self.assertNotIn("MEX", " ".join(first))
        self.assertEqual(first[first.index("--cabin") + 1], "economy,premium_economy")
        self.assertEqual(first[first.index("--flex-days") + 1], "3")
        self.assertEqual(first[first.index("--max-connections") + 1], "0")
        self.assertEqual(first[first.index("--depart-window") + 1], "08:00-12:00")
        self.assertEqual(first[first.index("--return-window") + 1], "15:00-20:00")
        self.assertEqual(first[first.index("--arrive-window") + 1], "14:00-18:00")
        self.assertEqual(first[first.index("--return-arrive-window") + 1], "19:00-23:00")
        self.assertEqual(first[first.index("--airlines") + 1], "UA,AA")
        self.assertEqual(first[first.index("--max-price") + 1], "1600")
        # Return dates differ by trip length (3 vs 5) from the midpoint departure date.
        mid = date.fromisoformat(first[first.index("--departure-date") + 1])
        self.assertEqual(first[first.index("--return-date") + 1], (mid.fromordinal(mid.toordinal() + 3)).isoformat())
        self.assertEqual(second[second.index("--return-date") + 1], (mid.fromordinal(mid.toordinal() + 5)).isoformat())

    def test_duffel_sweep_dry_run_one_way_omits_return_date(self):
        spec = {
            "origins": ["LAX"],
            "destinations": ["CUN"],
            "depart": {"from": "2027-03-04", "to": "2027-03-04"},
        }
        with mock.patch.object(cli.subprocess, "run", side_effect=AssertionError("must not call Duffel")):
            rows, calls = cli.duffel_sweep(spec, dry=True)

        self.assertEqual(rows, [])
        self.assertEqual(len(calls), 1)
        self.assertNotIn("--return-date", calls[0])
        self.assertEqual(calls[0][calls[0].index("--flex-days") + 1], "0")

    def test_ignav_sweep_dry_run_chunks_into_31_day_windows(self):
        spec = {
            "origins": ["LAX"],
            "destinations": ["CUN"],
            "depart": {"from": "2027-03-01", "to": "2027-05-05"},  # 66 days -> 31 + 31 + 4
            "trip_lengths": [4],
            "adults": 2,
            "max_connections": 0,
            "cabin": "business",
        }
        with mock.patch.object(cli, "ignav_post", side_effect=AssertionError("must not call Ignav")):
            rows, calls = cli.ignav_sweep(spec, dry=True)

        self.assertEqual(rows, [])
        self.assertEqual(len(calls), 3)
        ranges = [body["departure_date_range"] for _, body in calls]
        self.assertEqual(
            ranges,
            [
                {"start": "2027-03-01", "end": "2027-03-31"},
                {"start": "2027-04-01", "end": "2027-05-01"},
                {"start": "2027-05-02", "end": "2027-05-05"},
            ],
        )
        for endpoint, body in calls:
            self.assertEqual(endpoint, "POST /api/fares/cheapest-dates")
            self.assertEqual(body["stay_days"], 4)
            self.assertEqual(body["max_stops"], 0)
            self.assertEqual(body["cabin_class"], "business")
            self.assertEqual(body["adults"], 2)

    def test_ignav_sweep_dry_run_one_way_and_economy_defaults(self):
        spec = {
            "origins": ["LAX", "SNA"],
            "destinations": ["CUN"],
            "depart": {"from": "2027-03-01", "to": "2027-03-31"},  # exactly 31 days -> 1 window
            "cabin": "economy",
        }
        with mock.patch.object(cli, "ignav_post", side_effect=AssertionError("must not call Ignav")):
            rows, calls = cli.ignav_sweep(spec, dry=True)

        self.assertEqual(rows, [])
        self.assertEqual(len(calls), 2)
        self.assertEqual([body["origin"] for _, body in calls], ["LAX", "SNA"])
        for _, body in calls:
            self.assertNotIn("stay_days", body)
            self.assertNotIn("cabin_class", body)
            self.assertNotIn("max_stops", body)
            self.assertEqual(body["adults"], 1)


if __name__ == "__main__":
    unittest.main()
