import json
import unittest

import pandas as pd

from tests.helpers import codes, generic_cfg, identity_mapping, run
from validation_eda.core.checks.base import EmptyDatasetError


def df_of(**cols):
    return pd.DataFrame(cols)


class QualityScoreTests(unittest.TestCase):
    """Hand-calculated: 3 required fields x 5 rows = 15 cells, 1 blank. Checked cells (date, amt) = 9, 1 invalid."""

    def setUp(self):
        self.df = df_of(id=list("ABCDE"), when=["30/06/2026", "31/07/2026", "31/08/2026", "99/99/2026", "31/10/2026"],
                        amt=["10", "20", "", "40", "50"])

    def test_components_and_overall(self):
        r = run(self.df, generic_cfg())
        c = r.quality["components"]
        self.assertAlmostEqual(c["completeness"]["score"], 93.3, places=1)     # 14/15
        self.assertAlmostEqual(c["validity"]["score"], 88.9, places=1)         # 8/9
        self.assertEqual(c["uniqueness"]["score"], 100.0)
        self.assertEqual(r.quality["overall_score"], 93.4)                     # 100*(.4*14/15+.35*8/9+.25)
        self.assertEqual(r.quality["band"], "good")

    def test_changing_weights_in_config_changes_the_score(self):
        cfg = generic_cfg(quality={"weights": {"completeness": 0.5, "validity": 0.3, "uniqueness": 0.2}})
        self.assertEqual(run(self.df, cfg).quality["overall_score"], 93.3)

    def test_bad_weights_rejected(self):
        with self.assertRaises(ValueError):
            generic_cfg(quality={"weights": {"completeness": 0.5, "validity": 0.5, "uniqueness": 0.5}})

    def test_explanation_is_plain_language(self):
        self.assertIn("completeness", run(self.df, generic_cfg()).quality["explanation"])


class MissingAndTypeTests(unittest.TestCase):
    def test_missing_is_flagged_and_never_zero(self):
        r = run(df_of(id=["A", "B"], when=["30/06/2026", "31/07/2026"], amt=["", "5"]), generic_cfg())
        self.assertEqual(len(codes(r, "NULL_REQUIRED")), 1)
        self.assertTrue(pd.isna(r.normalized["amt"].iloc[0]))

    def test_zero_is_kept_as_zero_and_distinct_from_missing(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier", "required": True},
                                  {"name": "when", "type": "date", "required": True},
                                  {"name": "amt", "type": "money", "required": True, "flag_zero": True}])
        r = run(df_of(id=["A", "B"], when=["30/06/2026", "31/07/2026"], amt=["0", ""]), cfg)
        self.assertEqual(r.normalized["amt"].iloc[0], 0.0)
        self.assertEqual(len(codes(r, "ZERO_VALUE")), 1)
        self.assertEqual(len(codes(r, "NULL_REQUIRED")), 1)

    def test_text_in_numeric_field(self):
        r = run(df_of(id=["A"], when=["30/06/2026"], amt=["abc"]), generic_cfg())
        self.assertEqual(len(codes(r, "TYPE_MISMATCH")), 1)
        self.assertTrue(pd.isna(r.normalized["amt"].iloc[0]))        # not coerced silently

    def test_negative_value_breaks_range(self):
        r = run(df_of(id=["A"], when=["30/06/2026"], amt=["-5"]), generic_cfg())
        self.assertEqual(len(codes(r, "RANGE_VIOLATION")), 1)

    def test_category_not_allowed(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier", "required": True},
                                  {"name": "cat", "type": "category", "allowed": ["a", "b"]}])
        r = run(df_of(id=["A", "B"], cat=["A", "zzz"]), cfg)
        self.assertEqual(len(codes(r, "CATEGORY_NOT_ALLOWED")), 1)


class DateTests(unittest.TestCase):
    def test_day_first_period(self):
        r = run(df_of(id=["A"], when=["04/05/2026"], amt=["1"]), generic_cfg())
        self.assertEqual(r.normalized["__period"].iloc[0], "2026-05")

    def test_month_first_value_flagged_invalid(self):
        r = run(df_of(id=["A"], when=["05/25/2026"], amt=["1"]), generic_cfg())
        self.assertEqual(len(codes(r, "DATE_INVALID")), 1)

    def test_ambiguity_flag_is_configurable(self):
        r = run(df_of(id=["A"], when=["04/05/2026"], amt=["1"]), generic_cfg(flag_ambiguous_dates=True))
        self.assertEqual(len(codes(r, "DATE_AMBIGUOUS")), 1)

    def test_future_and_ancient_dates(self):
        r = run(df_of(id=["A", "B"], when=["01/01/2030", "01/01/1990"], amt=["1", "1"]), generic_cfg())
        self.assertEqual(len(codes(r, "DATE_OUT_OF_RANGE")), 2)

    def test_blank_date_stays_blank(self):
        r = run(df_of(id=["A"], when=[""], amt=["1"]), generic_cfg())
        self.assertEqual(len(codes(r, "NULL_REQUIRED")), 1)
        self.assertEqual(len(codes(r, "DATE_INVALID")), 0)

    def test_unmapped_date_like_column_is_only_suggested(self):
        d = df_of(id=list("ABCDEF"), when=["30/06/2026"] * 6, amt=["1"] * 6, mystery=["01/02/2026"] * 6)
        m = identity_mapping(d, generic_cfg())
        r = run(d, generic_cfg(), mapping=m)
        self.assertEqual(len(codes(r, "LOOKS_LIKE_DATE_UNMAPPED")), 1)
        self.assertNotIn("mystery", r.mapped_fields.values())          # mapping unchanged


class CurrencyTests(unittest.TestCase):
    def test_header_currency_detected(self):
        d = df_of(id=["A"], when=["30/06/2026"]); d["amt (INR Lakh)"] = ["5"]
        cfg = generic_cfg()
        m = identity_mapping(d, cfg); m.columns[2].field = "amt"; m.columns[2].status = "auto_mapped"
        r = run(d, cfg, mapping=m)
        self.assertEqual(r.currency["amt"], {"currency": "INR", "scale": "lakh", "source": "header"})
        self.assertEqual(len(codes(r, "CURRENCY_NOT_DECLARED")), 0)

    def test_never_assumed(self):
        r = run(df_of(id=["A"], when=["30/06/2026"], amt=["5"]), generic_cfg())
        self.assertEqual(len(codes(r, "CURRENCY_NOT_DECLARED")), 1)
        self.assertIsNone(r.currency["amt"]["currency"])

    def test_declared_by_user_resolves_it(self):
        r = run(df_of(id=["A"], when=["30/06/2026"], amt=["5"]), generic_cfg(), declared_currency="INR")
        self.assertEqual(len(codes(r, "CURRENCY_NOT_DECLARED")), 0)
        self.assertEqual(r.currency["amt"]["source"], "declared")

    def test_two_currencies_in_one_field_are_not_combined(self):
        r = run(df_of(id=["A", "B"], when=["30/06/2026", "31/07/2026"], amt=["₹100", "$100"]), generic_cfg())
        self.assertGreaterEqual(len(codes(r, "CURRENCY_MIXED")), 1)
        self.assertIsNone(r.currency["amt"]["currency"])

    def test_different_currency_across_fields_is_flagged(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "a", "type": "money"},
                                  {"name": "b", "type": "money"}])
        d = df_of(id=["A"], a=["₹5"], b=["$5"])
        r = run(d, cfg)
        self.assertTrue(any(i.field is None for i in codes(r, "CURRENCY_MIXED")))

    def test_required_unit_flagged_when_missing(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier"},
                                  {"name": "w", "type": "number", "unit_required": True}])
        r = run(df_of(id=["A"], w=["5"]), cfg)
        self.assertEqual(len(codes(r, "UNIT_NOT_DECLARED")), 1)


class DuplicateTests(unittest.TestCase):
    CFG = dict(duplicate={"key": ["id", "name"], "identifier_field": "id", "flag_identifier_conflict": True})

    def d(self, rows):
        return pd.DataFrame(rows, columns=["id", "name", "when", "amt"])

    def test_id_and_name_both_match_is_a_duplicate_row(self):
        r = run(self.d([["C1", "Asha", "30/06/2026", "5"], ["C1", "Asha", "30/06/2026", "5"]]), generic_cfg(**self.CFG))
        self.assertEqual(len(codes(r, "DUPLICATE_ROW")), 1)
        self.assertEqual(r.normalized["__use_in_analysis"].tolist(), [True, False])
        self.assertEqual(len(r.normalized), 2)                         # nothing deleted

    def test_name_alone_is_never_a_duplicate(self):
        r = run(self.d([["C1", "Asha", "30/06/2026", "5"], ["C2", "Asha", "30/06/2026", "5"]]), generic_cfg(**self.CFG))
        self.assertEqual(len(codes(r)), len([i for i in r.issues if i.issue_code not in ("DUPLICATE_ROW", "DUPLICATE_KEY_CONFLICT")]))
        self.assertEqual(len(codes(r, "DUPLICATE_ROW")) + len(codes(r, "DUPLICATE_KEY_CONFLICT")), 0)

    def test_same_id_different_name_is_a_conflict(self):
        r = run(self.d([["C1", "Rohan Das", "30/06/2026", "5"], ["C1", "Rohan Dass", "30/06/2026", "5"]]), generic_cfg(**self.CFG))
        self.assertEqual(len(codes(r, "DUPLICATE_KEY_CONFLICT")), 1)
        self.assertEqual(len(codes(r, "DUPLICATE_ROW")), 0)

    def test_same_key_different_values_is_a_conflict_and_held_out(self):
        r = run(self.d([["C1", "Asha", "30/06/2026", "5"], ["C1", "Asha", "30/06/2026", "9"]]), generic_cfg(**self.CFG))
        self.assertEqual(len(codes(r, "DUPLICATE_KEY_CONFLICT")), 2)
        self.assertEqual(r.normalized["__use_in_analysis"].tolist(), [False, False])

    def test_no_key_configured_skips_the_check(self):
        r = run(self.d([["C1", "Asha", "30/06/2026", "5"]] * 2), generic_cfg())
        self.assertEqual(r.duplicates["skipped_reason"], "no_duplicate_key_configured")
        self.assertEqual(len(codes(r, "DUPLICATE_ROW")), 0)

    def test_key_column_missing_skips_and_recommends_unique_id(self):
        d = pd.DataFrame({"name": ["A", "A"], "when": ["30/06/2026"] * 2, "amt": ["5", "5"]})
        r = run(d, generic_cfg(**self.CFG))
        self.assertEqual(r.duplicates["skipped_reason"], "key_fields_not_mapped")
        self.assertIn("ADD_UNIQUE_ID", [x["code"] for x in r.recommendations])

    def test_messages_never_contain_names_or_ids(self):
        cfg = generic_cfg(fields=[{"name": "id", "type": "identifier", "required": True, "sensitive": True},
                                  {"name": "name", "type": "text", "role": "name", "sensitive": True},
                                  {"name": "when", "type": "date", "required": True},
                                  {"name": "amt", "type": "money", "required": True}], **self.CFG)
        r = run(self.d([["SECRET-ID", "Secret Name", "30/06/2026", "5"]] * 2 + [["SECRET-ID", "Other Name", "30/06/2026", "5"]]), cfg)
        blob = json.dumps([i.to_dict() for i in r.issues])
        for secret in ("SECRET-ID", "Secret Name", "Other Name"):
            self.assertNotIn(secret, blob)


class OutlierTests(unittest.TestCase):
    def test_flags_but_never_removes(self):
        vals = ["10", "11", "12", "10", "11", "12", "10", "11", "500"]
        d = df_of(id=list("ABCDEFGHI"), when=["30/06/2026"] * 9, amt=vals)
        r = run(d, generic_cfg())
        self.assertEqual(len(codes(r, "OUTLIER")), 1)
        self.assertEqual(codes(r, "OUTLIER")[0].source_row_number, 10)
        self.assertEqual(len(r.normalized), len(d))
        self.assertEqual(r.normalized["amt"].iloc[8], 500.0)           # unchanged

    def test_too_few_values_is_skipped_with_reason(self):
        r = run(df_of(id=list("ABCDE"), when=["30/06/2026"] * 5, amt=["1", "2", "3", "4", "900"]), generic_cfg())
        self.assertEqual(r.outliers["fields"]["amt"]["skipped_reason"], "too_few_values")
        self.assertEqual(len(codes(r, "OUTLIER")), 0)

    def test_no_spread_is_skipped(self):
        r = run(df_of(id=list("ABCDEFGHIJ"), when=["30/06/2026"] * 10, amt=["7"] * 10), generic_cfg())
        self.assertEqual(r.outliers["fields"]["amt"]["skipped_reason"], "no_spread")

    def test_can_be_switched_off(self):
        vals = ["10", "11", "12", "10", "11", "12", "10", "11", "500"]
        r = run(df_of(id=list("ABCDEFGHI"), when=["30/06/2026"] * 9, amt=vals), generic_cfg(outliers={"enabled": False}))
        self.assertEqual(len(codes(r, "OUTLIER")), 0)

    def test_peer_groups_are_not_part_of_release_1(self):
        r = run(df_of(id=list("AB"), when=["30/06/2026"] * 2, amt=["1", "2"]), generic_cfg())
        self.assertEqual(r.outliers["peer_groups"], "not_implemented_in_release_1")


class PeriodTests(unittest.TestCase):
    def test_no_time_dimension(self):
        d = df_of(id=["A"], amt=["5"])
        r = run(d, generic_cfg(fields=[{"name": "id", "type": "identifier"}, {"name": "amt", "type": "money"}],
                               primary_date_field=None, entity_field=None))
        self.assertEqual(len(codes(r, "NO_TIME_DIMENSION")), 1)
        self.assertIn("ADD_DATE_COLUMN", [x["code"] for x in r.recommendations])

    def test_insufficient_periods(self):
        r = run(df_of(id=["A", "A"], when=["30/06/2026", "31/07/2026"], amt=["1", "2"]), generic_cfg())
        self.assertEqual(len(codes(r, "INSUFFICIENT_PERIODS")), 1)
        self.assertIn("ADD_MORE_PERIODS", [x["code"] for x in r.recommendations])

    def test_missing_month_is_a_gap(self):
        r = run(df_of(id=["A", "A", "A"], when=["30/06/2026", "31/08/2026", "30/09/2026"], amt=["1", "2", "3"]), generic_cfg())
        gap = codes(r, "PERIOD_GAP")
        self.assertEqual(len(gap), 1)
        self.assertEqual(gap[0].details["missing_periods"], ["2026-07"])


class MappingTests(unittest.TestCase):
    def test_missing_required_column(self):
        d = df_of(id=["A"], when=["30/06/2026"])
        r = run(d, generic_cfg())
        self.assertEqual(len(codes(r, "COLUMN_MISSING")), 1)
        self.assertEqual(r.quality["components"]["completeness"]["score"], 66.7)    # 2 of 3 required cells present

    def test_unconfirmed_mapping_blocks_dependent_checks(self):
        d = df_of(id=["A"], when=["30/06/2026"], amt=["5"])
        m = identity_mapping(d, generic_cfg())
        m.columns[2].status = "needs_confirmation"
        r = run(d, generic_cfg(), mapping=m)
        self.assertEqual(len(codes(r, "MAPPING_NOT_CONFIRMED")), 1)
        self.assertNotIn("amt", r.mapped_fields)
        self.assertIn("CONFIRM_MAPPING", [x["code"] for x in r.recommendations])


class EdgeFileTests(unittest.TestCase):
    def test_empty_and_header_only(self):
        with self.assertRaises(EmptyDatasetError):
            run(pd.DataFrame(columns=["id", "when", "amt"]), generic_cfg())
        with self.assertRaises(EmptyDatasetError):
            run(pd.DataFrame(), generic_cfg())

    def test_single_row(self):
        r = run(df_of(id=["A"], when=["30/06/2026"], amt=["5"]), generic_cfg())
        self.assertEqual(r.row_count, 1)

    def test_all_null_column(self):
        r = run(df_of(id=list("AB"), when=["30/06/2026", "31/07/2026"], amt=["", ""]), generic_cfg())
        self.assertEqual(len(codes(r, "NULL_REQUIRED")), 2)
        self.assertEqual(r.field_health["amt"]["missing_ratio"], 1.0)

    def test_constant_column_and_mixed_types(self):
        r = run(df_of(id=list("ABC"), when=["30/06/2026"] * 3, amt=["5", "five", "5"]), generic_cfg())
        self.assertEqual(len(codes(r, "TYPE_MISMATCH")), 1)

    def test_raw_input_is_never_modified(self):
        d = df_of(id=["A", "A"], when=["30/06/2026"] * 2, amt=["5", "abc"])
        before = d.copy(deep=True)
        run(d, generic_cfg(duplicate={"key": ["id", "when"]}))
        pd.testing.assert_frame_equal(d, before)


class ConfigTests(unittest.TestCase):
    def test_new_sub_sector_needs_only_a_config_file(self):
        import os, tempfile
        from validation_eda.config.loader import ConfigRegistry
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "toy_mfg.yaml"), "w") as fh:
                fh.write("key: toy_mfg\nname: Toy Manufacturer\nsector: manufacturing\nprimary_date_field: day\n"
                         "fields:\n  - {name: batch_id, type: identifier, required: true}\n"
                         "  - {name: day, type: date, required: true}\n"
                         "  - {name: output_kg, type: number, required: true, min: 0, unit_required: true}\n")
            reg = ConfigRegistry(extra_dirs=[tmp])
            cfg = reg.get("toy_mfg")
            d = df_of(batch_id=["B1"], day=["30/06/2026"], output_kg=["12"])
            r = run(d, cfg)
            self.assertEqual(len(codes(r, "UNIT_NOT_DECLARED")), 1)     # sector-specific rule came from config only

    def test_all_four_sectors_exist(self):
        from tests.helpers import registry
        self.assertEqual(registry().sectors(), ["finance", "healthcare", "manufacturing", "startups"])

    def test_typos_in_config_are_rejected(self):
        with self.assertRaises(ValueError):
            generic_cfg(dupliacte={})


if __name__ == "__main__":
    unittest.main()
