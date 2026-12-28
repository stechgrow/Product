"""Engine results versus the hand-derived expected results of the SYNTHETIC sample datasets."""
import json
import os
import unittest
from collections import Counter

import pandas as pd

from tests.helpers import AS_OF, ROOT, library, registry
from validation_eda.adapters.dev_mapper import map_headers
from validation_eda.core.engine import RunOptions, run_validation

SD = os.path.join(ROOT, "sample_data")


def load(name, sub):
    df = pd.read_csv(os.path.join(SD, name), dtype=str, keep_default_na=False)
    cfg = registry().get(sub)
    res = run_validation(df, map_headers(list(df.columns), cfg), cfg, RunOptions(as_of=AS_OF), library())
    with open(os.path.join(SD, name.replace(".csv", "_expected.json"))) as fh:
        exp = json.load(fh)
    return df, res, exp


class SaasSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.res, cls.exp = load("saas_company_monthly.csv", "saas_startups")
        cls.counts = Counter(i.issue_code for i in cls.res.issues)

    def test_row_count(self):
        self.assertEqual(self.res.row_count, self.exp["row_count"])

    def test_every_planted_issue_count_matches(self):
        for code, n in self.exp["expected_issue_counts"].items():
            self.assertEqual(self.counts[code], n, code)

    def test_no_unexpected_issue_codes(self):
        allowed = set(self.exp["expected_issue_counts"]) | {"OUTLIER"}
        self.assertEqual(set(self.counts) - allowed, set())

    def test_planted_rows_are_the_flagged_rows(self):
        by_code = {}
        for i in self.res.issues:
            by_code.setdefault(i.issue_code, set()).add(i.source_row_number)
        for code, rows in self.exp["planted"].items():
            if code.startswith("OUTLIER") or code.startswith("PERIOD_GAP"):
                continue
            if code in by_code and isinstance(rows, list) and rows and isinstance(rows[0], int):
                self.assertEqual(by_code[code], set(rows), code)
        self.assertIn(self.exp["planted"]["OUTLIER_must_include"][0], by_code["OUTLIER"])
        self.assertEqual(by_code["PERIOD_GAP"], set(self.exp["planted"]["PERIOD_GAP_entities_first_rows"]))

    def test_quality_score_matches_the_hand_calculation(self):
        q, e = self.res.quality, self.exp["quality"]
        for k in ("completeness", "validity", "uniqueness"):
            self.assertEqual(q["components"][k]["score"], e[k], k)
        self.assertEqual(q["overall_score"], e["overall_score"])
        self.assertEqual(q["band"], e["band"])

    def test_nothing_is_deleted_or_modified(self):
        self.assertEqual(len(self.res.normalized), len(self.df))
        row = self.res.normalized[self.res.normalized["__source_row"] == self.exp["planted"]["OUTLIER_must_include"][0]]
        self.assertEqual(float(row["revenue_amount"].iloc[0]), 1500.0)       # outlier kept as-is

    def test_analysis_exclusions(self):
        used = int(self.res.normalized["__use_in_analysis"].sum())
        self.assertEqual(used, self.exp["analytics"]["rows_used_in_analysis"])

    def test_currency_rules(self):
        self.assertEqual(self.res.currency["revenue_amount"]["currency"], "INR")
        self.assertIsNone(self.res.currency["funding_amount"]["currency"])     # header had no currency; never assumed

    def test_unmapped_column_preserved_in_report(self):
        self.assertIn("Last Login", self.res.unmapped_columns)

    def test_kpi_readiness_uses_the_library(self):
        r = {k["kpi"]: k for k in self.res.readiness}
        self.assertEqual(r["CAC"]["status"], "ready")            # acquisition_spend + new_customers mapped and clean
        self.assertEqual(r["MRR"]["status"], "ready")
        self.assertEqual(r["ARR"]["status"], "blocked")          # annual_recurring_revenue not in the file
        self.assertEqual(r["Customer Churn Rate"]["status"], "blocked")
        blocked_reasons = [f["reason"] for f in r["Customer Churn Rate"]["required_fields"] if f["status"] == "blocked"]
        self.assertTrue(blocked_reasons)

    def test_affected_kpis_are_named(self):
        revenue_issues = [i for i in self.res.issues if i.field == "expense_amount"]
        self.assertTrue(any("Expense Trend" in i.affected_kpis for i in revenue_issues))

    def test_outlier_policy_is_whole_dataset_flag_only(self):
        self.assertEqual(self.res.outliers["scope"], "whole_dataset")
        flagged = set(self.res.outliers["fields"]["revenue_amount"]["flagged_rows"])
        self.assertGreater(len(flagged), 1)        # large Series B companies are flagged too: documented limitation


class NbfcSampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.res, cls.exp = load("nbfc_customers.csv", "nbfcs")
        cls.counts = Counter(i.issue_code for i in cls.res.issues)

    def test_duplicate_rules(self):
        self.assertEqual(self.counts["DUPLICATE_ROW"], 1)
        self.assertEqual(self.counts["DUPLICATE_KEY_CONFLICT"], 3)
        rows = {c: sorted(i.source_row_number for i in self.res.issues if i.issue_code == c)
                for c in ("DUPLICATE_ROW", "DUPLICATE_KEY_CONFLICT")}
        self.assertEqual(rows["DUPLICATE_ROW"], self.exp["planted"]["DUPLICATE_ROW"])
        self.assertEqual(rows["DUPLICATE_KEY_CONFLICT"], sorted(self.exp["planted"]["DUPLICATE_KEY_CONFLICT"]))

    def test_same_name_different_id_is_not_flagged(self):
        flagged = {i.source_row_number for i in self.res.issues if i.issue_code.startswith("DUPLICATE")}
        for r in self.exp["planted"]["not_flagged_same_name_different_id"]:
            self.assertNotIn(r, flagged)

    def test_quality_score(self):
        self.assertEqual(self.res.quality["overall_score"], self.exp["quality"]["overall_score"])
        self.assertEqual(self.res.quality["components"]["uniqueness"]["score"], self.exp["quality"]["uniqueness"])

    def test_no_names_or_ids_in_any_message(self):
        blob = json.dumps([i.to_dict() for i in self.res.issues])
        for secret in ["Meera", "Iyer", "Rohan", "Dass", "Sunil", "C003", "C004", "C006", "Priya"]:
            self.assertNotIn(secret, blob)

    def test_non_saas_sample_runs_on_the_same_engine(self):
        self.assertEqual(self.res.cfg.sector, "finance")
        self.assertEqual(int(self.res.normalized["__use_in_analysis"].sum()), self.exp["analytics"]["rows_used_in_analysis"])

    def test_kpis_come_from_the_nbfc_library_entries(self):
        names = {k["kpi"] for k in self.res.readiness}
        self.assertIn("EMI Collection Rate", names)
        self.assertEqual({k["kpi"]: k["status"] for k in self.res.readiness}["EMI Collection Rate"], "blocked")


if __name__ == "__main__":
    unittest.main()
