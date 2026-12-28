import datetime as dt
import unittest

from tests import helpers  # noqa: F401
from validation_eda.core.parsing import header_hints, parse_date, parse_number


class NumberTests(unittest.TestCase):
    def test_indian_grouping(self):
        p = parse_number("1,20,000")
        self.assertTrue(p.ok); self.assertEqual(p.value, 120000.0)

    def test_western_grouping_and_decimals(self):
        self.assertEqual(parse_number("1,234,567.50").value, 1234567.5)

    def test_currency_symbol_detected(self):
        p = parse_number("₹1,20,000")
        self.assertEqual((p.ok, p.value, p.currency), (True, 120000.0, "INR"))

    def test_percent_and_negative(self):
        self.assertTrue(parse_number("12.5%").percent)
        self.assertEqual(parse_number("(500)").value, -500.0)
        self.assertEqual(parse_number("-40").value, -40.0)

    def test_scale_is_recorded_not_multiplied(self):
        p = parse_number("12 lakh")
        self.assertEqual((p.value, p.scale), (12.0, "lakh"))

    def test_rejects_garbage_and_bad_grouping(self):
        for bad in ["abc", "N/A", "1,23", "", "12-", "1e5"]:
            self.assertFalse(parse_number(bad).ok, bad)


class DateTests(unittest.TestCase):
    def test_day_first_is_default_for_indian_data(self):
        self.assertEqual(parse_date("04/05/2026").value, dt.date(2026, 5, 4))

    def test_month_first_when_configured(self):
        self.assertEqual(parse_date("04/05/2026", dayfirst=False).value, dt.date(2026, 4, 5))

    def test_month_first_value_is_invalid_under_day_first(self):
        self.assertEqual(parse_date("05/25/2026").status, "invalid")
        self.assertEqual(parse_date("25/05/2026").value, dt.date(2026, 5, 25))

    def test_ambiguity_flag(self):
        self.assertEqual(parse_date("04/05/2026", flag_ambiguous=True).status, "ambiguous")
        self.assertTrue(parse_date("25/05/2026", flag_ambiguous=True).ok)
        self.assertTrue(parse_date("05/05/2026", flag_ambiguous=True).ok)   # same either way

    def test_other_formats(self):
        self.assertEqual(parse_date("2026-05-04").value, dt.date(2026, 5, 4))
        self.assertEqual(parse_date("2026-05-04 10:30:00").value, dt.date(2026, 5, 4))
        self.assertEqual(parse_date("4 May 2026").value, dt.date(2026, 5, 4))
        self.assertEqual(parse_date("May 4, 2026").value, dt.date(2026, 5, 4))
        m = parse_date("2026-05"); self.assertTrue(m.month_level); self.assertEqual(m.value, dt.date(2026, 5, 1))

    def test_invalid_dates(self):
        for bad in ["31/04/2026", "31/11/2026", "30/02/2026", "04/05/26", "not a date", "", "2026-13-01"]:
            self.assertFalse(parse_date(bad).ok, bad)


class HeaderTests(unittest.TestCase):
    def test_hints(self):
        self.assertEqual(header_hints("Revenue (INR Lakh)"), {"currency": "INR", "scale": "lakh", "unit": None})
        self.assertEqual(header_hints("Weight (kg)")["unit"], "kg")
        self.assertEqual(header_hints("Amount ₹")["currency"], "INR")
        self.assertEqual(header_hints("Revenue")["currency"], None)


if __name__ == "__main__":
    unittest.main()
