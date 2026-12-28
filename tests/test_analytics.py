import json
import unittest

import pandas as pd

from tests.helpers import generic_cfg, run
from validation_eda.analytics import breakdown, correlation, descriptive, distribution, summary, table, trend
from validation_eda.analytics.common import UnknownColumn
from validation_eda.analytics.table import BadTableRequest


def monthly(n_months=4, with_cat=True):
    rows = []
    for m in range(n_months):
        for e, amt in (("A", 10), ("B", 20)):
            rows.append({"id": e, "when": f"28/{m + 6:02d}/2026", "amt": str(amt + m), "cat": "x" if e == "A" else "y"})
    d = pd.DataFrame(rows)
    return d if with_cat else d.drop(columns="cat")


CAT = dict(fields=[{"name": "id", "type": "identifier", "required": True}, {"name": "when", "type": "date", "required": True},
                   {"name": "amt", "type": "money", "required": True, "min": 0, "trend": True},
                   {"name": "cat", "type": "category"}], entity_field="id")


class TrendTests(unittest.TestCase):
    def test_trend_values_are_hand_checkable(self):
        r = run(monthly(4), generic_cfg(**CAT))
        t = trend.build_trend(r)
        self.assertEqual(t["status"], "available")
        self.assertEqual([p["value"] for p in t["points"]], [30.0, 32.0, 34.0, 36.0])   # (10+m)+(20+m)
        self.assertTrue(all(p["complete"] for p in t["points"]))

    def test_fewer_than_three_periods_is_insufficient(self):
        t = trend.build_trend(run(monthly(2), generic_cfg(**CAT)))
        self.assertEqual((t["status"], t["reason_code"]), ("insufficient_data", "INSUFFICIENT_PERIODS"))
        self.assertIsNone(t["points"])

    def test_exactly_three_periods_is_enough(self):
        self.assertEqual(trend.build_trend(run(monthly(3), generic_cfg(**CAT)))["status"], "available")

    def test_no_date_column_means_no_trend_but_other_cards_still_work(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "amt", "type": "money"}])
        r = run(monthly(3).drop(columns=["when", "cat"]), cfg)
        t = trend.build_trend(r)
        self.assertEqual((t["status"], t["reason_code"]), ("unavailable", "NO_TIME_DIMENSION"))
        self.assertEqual(descriptive.summary_cards(r)[0]["status"], "available")

    def test_gap_stays_null_never_zero_and_is_marked_partial(self):
        d = monthly(4)
        d = d[~((d["id"] == "B") & (d["when"] == "28/08/2026"))]
        t = trend.build_trend(run(d, generic_cfg(**CAT)))
        pt = {p["period"]: p for p in t["points"]}
        self.assertEqual(pt["2026-08"]["value"], 12.0)             # only A reported (10+2)
        self.assertFalse(pt["2026-08"]["complete"])
        self.assertEqual(t["partial_periods"], 1)

    def test_a_period_with_no_data_is_null_not_zero(self):
        d = monthly(4)
        d = d[d["when"] != "28/08/2026"]
        t = trend.build_trend(run(d, generic_cfg(**CAT)))
        self.assertIsNone({p["period"]: p for p in t["points"]}["2026-08"]["value"])


class BreakdownTests(unittest.TestCase):
    def test_top_n_plus_other(self):
        d = pd.DataFrame({"id": list("ABCDE"), "when": ["28/06/2026"] * 5, "amt": ["50", "40", "30", "20", "10"],
                          "cat": ["a", "b", "c", "d", "e"]})
        b = breakdown.build_breakdown(run(d, generic_cfg(**CAT)), top_n=3)
        self.assertEqual([(i["label"], i["value"]) for i in b["items"]], [("a", 50.0), ("b", 40.0), ("c", 30.0), ("Other", 30.0)])

    def test_no_category_column(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "when", "type": "date"},
                                  {"name": "amt", "type": "money"}])
        b = breakdown.build_breakdown(run(monthly(3, with_cat=False), cfg))
        self.assertEqual((b["status"], b["reason_code"]), ("unavailable", "NO_CATEGORY_FIELD"))

    def test_single_value_category_is_not_a_breakdown(self):
        d = monthly(3); d["cat"] = "same"
        self.assertEqual(breakdown.build_breakdown(run(d, generic_cfg(**CAT)))["reason_code"], "NO_CATEGORY_FIELD")


class DistributionTests(unittest.TestCase):
    def test_histogram_counts_add_up(self):
        d = pd.DataFrame({"id": list("ABCDEF"), "when": ["28/06/2026"] * 6, "amt": ["1", "2", "3", "4", "5", "6"]})
        out = distribution.build_distribution(run(d, generic_cfg(**CAT)), "amt", 3)
        self.assertEqual(sum(b["count"] for b in out["bins"]), 6)
        self.assertEqual(len(out["bins"]), 3)

    def test_constant_column(self):
        d = pd.DataFrame({"id": list("AB"), "when": ["28/06/2026"] * 2, "amt": ["7", "7"]})
        self.assertEqual(distribution.build_distribution(run(d, generic_cfg(**CAT)), "amt")["bins"][0]["count"], 2)

    def test_unknown_column_and_bad_bins(self):
        r = run(monthly(3), generic_cfg(**CAT))
        with self.assertRaises(UnknownColumn):
            distribution.build_distribution(r, "nope")
        with self.assertRaises(ValueError):
            distribution.build_distribution(r, "amt", 0)

    def test_category_counts(self):
        out = distribution.build_distribution(run(monthly(3), generic_cfg(**CAT)), "cat")
        self.assertEqual({c["label"]: c["count"] for c in out["categories"]}, {"x": 3, "y": 3})


class CorrelationTests(unittest.TestCase):
    def test_perfect_correlation(self):
        n = 40
        d = pd.DataFrame({"id": [f"i{i}" for i in range(n)], "when": ["28/06/2026"] * n,
                          "a": [str(i) for i in range(n)], "b": [str(2 * i + 1) for i in range(n)]})
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "when", "type": "date"},
                                  {"name": "a", "type": "number"}, {"name": "b", "type": "number"}])
        c = correlation.build_correlations(run(d, cfg))
        self.assertEqual(c["status"], "available")
        self.assertAlmostEqual(c["matrix"][0][1], 1.0, places=4)

    def test_small_sample_is_insufficient(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "when", "type": "date"},
                                  {"name": "a", "type": "number"}, {"name": "b", "type": "number"}])
        d = pd.DataFrame({"id": list("ABC"), "when": ["28/06/2026"] * 3, "a": ["1", "2", "3"], "b": ["2", "4", "6"]})
        self.assertEqual(correlation.build_correlations(run(d, cfg))["status"], "insufficient_data")

    def test_one_numeric_field_is_unavailable(self):
        self.assertEqual(correlation.build_correlations(run(monthly(3), generic_cfg(**CAT)))["status"], "unavailable")


class TableTests(unittest.TestCase):
    def test_pagination_and_sort(self):
        r = run(monthly(4), generic_cfg(**CAT))
        t = table.build_table(r, page=2, page_size=3, sort_key="amt", direction="asc")
        self.assertEqual(t["pagination"], {"page": 2, "page_size": 3, "total_rows": 8, "total_pages": 3})
        self.assertEqual(len(t["rows"]), 3)
        allrows = table.build_table(r, page=1, page_size=200, sort_key="amt", direction="asc")["rows"]
        self.assertEqual([x["amt"] for x in allrows], sorted(x["amt"] for x in allrows))

    def test_bad_requests(self):
        r = run(monthly(3), generic_cfg(**CAT))
        for kw in ({"page": 0}, {"page_size": 0}, {"page_size": 500}, {"direction": "sideways"}, {"sort_key": "nope"}):
            with self.assertRaises(BadTableRequest):
                table.build_table(r, **kw)

    def test_sensitive_columns_never_shown(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier", "sensitive": True},
                                  {"name": "when", "type": "date"}, {"name": "amt", "type": "money"}])
        t = table.build_table(run(monthly(3).drop(columns="cat"), cfg))
        self.assertNotIn("id", [c["key"] for c in t["columns"]])
        self.assertTrue(all("id" not in row for row in t["rows"]))


class JsonSafetyTests(unittest.TestCase):
    def test_no_nan_or_infinity_in_any_output(self):
        d = pd.DataFrame({"id": list("ABCDE"), "when": ["28/06/2026", "28/07/2026", "28/08/2026", "28/09/2026", "28/10/2026"],
                          "amt": ["", "", "5", "", "7"], "cat": ["x", "y", "x", "y", "x"]})
        r = run(d, generic_cfg(**CAT))
        for body in (summary.analysis_summary(r), summary.automated_eda(r)):
            json.dumps(body, allow_nan=False)           # raises if NaN / Infinity slipped through

    def test_all_values_missing_is_unavailable_not_zero(self):
        d = pd.DataFrame({"id": list("AB"), "when": ["28/06/2026", "28/07/2026"], "amt": ["", ""]})
        cards = descriptive.summary_cards(run(d, generic_cfg(**CAT)))
        self.assertEqual((cards[0]["status"], cards[0]["reason_code"]), ("unavailable", "ALL_VALUES_MISSING"))

    def test_summary_matches_hand_calculation(self):
        d = pd.DataFrame({"id": list("ABCD"), "when": ["28/06/2026"] * 4, "amt": ["10", "20", "", "40"]})
        card = descriptive.summary_cards(run(d, generic_cfg(**CAT)))[0]["stats"]
        self.assertEqual((card["count"], card["missing"], card["sum"], card["min"], card["max"]), (3, 1, 70.0, 10.0, 40.0))
        self.assertAlmostEqual(card["mean"], 23.3333, places=3)
        self.assertEqual(card["median"], 20.0)
        self.assertAlmostEqual(card["std"], 15.2753, places=3)       # sample std of 10,20,40

    def test_no_numeric_fields_makes_summary_unavailable(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier", "required": True}, {"name": "cat", "type": "category"}])
        out = summary.analysis_summary(run(pd.DataFrame({"id": ["A"], "cat": ["x"]}), cfg))
        self.assertEqual((out["status"], out["reason_code"]), ("unavailable", "NO_NUMERIC_FIELDS"))


class SampleSummaryTests(unittest.TestCase):
    def test_saas_sample_summary_shape_and_expectations(self):
        import os
        from tests.test_samples import load
        _, res, exp = load("saas_company_monthly.csv", "saas_startups")
        out = summary.analysis_summary(res)
        self.assertEqual(out["status"], "available")
        d = out["data"]
        self.assertEqual(d["dataset"]["periods_available"], exp["analytics"]["periods_available"])
        self.assertEqual(d["charts"]["trend"]["partial_periods"], exp["analytics"]["trend_partial_periods"])
        rev = next(c for c in d["summary_cards"] if c["field"] == "revenue_amount")
        self.assertEqual(rev["stats"]["missing"], exp["analytics"]["revenue_card_missing"])
        self.assertEqual(rev["unit"], "INR lakh")
        self.assertEqual(d["charts"]["breakdown"]["dimension"], "funding_stage")
        self.assertEqual(d["table"]["pagination"]["total_rows"], exp["analytics"]["rows_used_in_analysis"])
        self.assertEqual(out["meta"]["currency"], "INR")
        json.dumps(out, allow_nan=False)


if __name__ == "__main__":
    unittest.main()
