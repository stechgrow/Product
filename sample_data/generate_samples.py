"""Generates the SYNTHETIC sample datasets and their hand-derived expected results.

ALL VALUES ARE MADE UP. They are not real companies or customers. The expected results are derived from the list of
planted problems (not from running the engine), so the tests compare the engine against independent numbers.

    python sample_data/generate_samples.py
"""
from __future__ import annotations

import csv
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
MONTH_ENDS = ["30/06/2026", "31/07/2026", "31/08/2026", "30/09/2026", "31/10/2026", "30/11/2026"]
HEADERS = ["Startup ID", "Startup Name", "Sub-sector", "Funding Stage", "Reporting Date", "Revenue (INR Lakh)",
           "Expenses (INR Lakh)", "Cash Balance (INR Lakh)", "Funding Raised", "Employee Count", "MRR (INR Lakh)",
           "New Customers", "Acquisition Spend (INR Lakh)", "Last Login"]
NAMES = ["Nimbus Metrics", "Quillbase", "Orbit Ledger", "Brightpath Cloud", "Tessera Labs", "Harbor Stack",
         "Lumen Works", "Pivotal Desk", "Cinder Data", "Alder Systems", "Meridian Apps", "Kite Analytics"]
STAGES = [("Pre-Seed", 3), ("Seed", 4), ("Series A", 3), ("Series B", 2)]
PARAMS = {"Pre-Seed": (3, .12, 9, 120, 6), "Seed": (12, .08, 28, 400, 18),
          "Series A": (60, .05, 130, 2200, 70), "Series B": (250, .03, 520, 8000, 220)}


def saas():
    rng = random.Random(2026)
    startups = []
    for stage, n in STAGES:
        for _ in range(n):
            startups.append(stage)
    rows, key = [], {}
    for s, stage in enumerate(startups, start=1):
        rev0, g, exp0, cash0, emp0 = PARAMS[stage]
        jit = rng.uniform(0.75, 1.25)
        cash = cash0 * jit
        for m in range(1, 7):
            rev = round(rev0 * jit * (1 + g) ** (m - 1), 2)
            exp = round(exp0 * jit * (1 + 0.01 * m), 2)
            funding = 500 if (s == 5 and m == 3) else 0
            if s == 1 and m in (1, 2):
                rev = 0.0
            cash = round(cash + funding + rev - exp, 2)
            cust = rng.randint(2, 15)
            row = {"Startup ID": f"SG-SAAS-{s:03d}", "Startup Name": NAMES[s - 1], "Sub-sector": "SaaS Startups",
                   "Funding Stage": stage, "Reporting Date": MONTH_ENDS[m - 1],
                   "Revenue (INR Lakh)": f"{rev:.2f}", "Expenses (INR Lakh)": f"{exp:.2f}",
                   "Cash Balance (INR Lakh)": f"{cash:.2f}", "Funding Raised": str(funding),
                   "Employee Count": str(round(emp0 * jit * (1.02 ** (m - 1)))),
                   "MRR (INR Lakh)": f"{round(rev * 0.92, 2):.2f}", "New Customers": str(cust),
                   "Acquisition Spend (INR Lakh)": f"{round(cust * rng.uniform(0.3, 0.8) * (rev0 ** 0.5), 2):.2f}",
                   "Last Login": MONTH_ENDS[m - 1]}
            key[(s, m)] = row
    # ---- planted problems -------------------------------------------------------------------------------------
    key[(5, 2)]["Revenue (INR Lakh)"] = ""                    # NULL_REQUIRED
    key[(1, 6)]["Cash Balance (INR Lakh)"] = ""               # NULL_REQUIRED
    key[(8, 3)]["Expenses (INR Lakh)"] = "N/A"                # TYPE_MISMATCH
    key[(9, 5)]["Employee Count"] = "-5"                      # RANGE_VIOLATION
    key[(4, 6)]["Revenue (INR Lakh)"] = "1500.00"             # OUTLIER (planted, absurdly large)
    key[(10, 3)]["Reporting Date"] = "08/25/2026"             # DATE_INVALID (month-first typed in a day-first file)
    key[(12, 6)]["Reporting Date"] = "31/11/2026"             # DATE_INVALID (November has 30 days)
    key[(12, 2)]["Sub-sector"] = "FinTech Startups"           # CATEGORY_NOT_ALLOWED + INCONSISTENT_ATTRIBUTE
    key[(6, 5)]["Startup Name"] = NAMES[5] + " Ltd"           # INCONSISTENT_ATTRIBUTE
    ordered = [(s, m) for s in range(1, 13) for m in range(1, 7) if (s, m) != (11, 4)]   # (11,4) deleted: PERIOD_GAP
    out = [key[k] for k in ordered]
    out.append(dict(key[(3, 4)]))                                       # exact duplicate of S03 month 4
    conflict = dict(key[(7, 3)]); conflict["Revenue (INR Lakh)"] = f"{float(conflict['Revenue (INR Lakh)']) * 1.5:.2f}"
    out.append(conflict)                                                # same key as S07 month 3, different revenue
    row_of = {k: i + 2 for i, k in enumerate(ordered)}
    dup_row, conflict_row = len(ordered) + 2, len(ordered) + 3

    path = os.path.join(HERE, "saas_company_monthly.csv")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HEADERS)
        w.writeheader(); w.writerows(out)

    n = len(out)
    required_cells, required_missing = n * 10, 2
    checked = n * 10 - 2            # 10 fields with rules (sub_sector, date, revenue, expenses, cash, funding, employees, mrr, new_customers, spend) minus 2 blanks
    invalid = 5                     # N/A, negative employees, 2 invalid dates, FinTech sub-sector
    surplus = 2                     # 1 exact duplicate extra + 1 extra row in the conflict group
    c, v, u = 1 - required_missing / required_cells, 1 - invalid / checked, 1 - surplus / n
    score = round(100 * (0.40 * c + 0.35 * v + 0.25 * u), 1)
    expected = {
        "_note": "Derived by hand from the planted problems. SYNTHETIC data.",
        "row_count": n,
        "quality": {"completeness": round(100 * c, 1), "validity": round(100 * v, 1), "uniqueness": round(100 * u, 1),
                    "overall_score": score, "band": "good",
                    "counts": {"required_cells": required_cells, "required_missing": required_missing,
                               "checked_cells": checked, "invalid_cells": invalid, "surplus_rows": surplus}},
        "expected_issue_counts": {"NULL_REQUIRED": 2, "TYPE_MISMATCH": 1, "RANGE_VIOLATION": 1, "DATE_INVALID": 2,
                                  "CATEGORY_NOT_ALLOWED": 1, "INCONSISTENT_ATTRIBUTE": 2, "DUPLICATE_ROW": 1,
                                  "DUPLICATE_KEY_CONFLICT": 2, "PERIOD_GAP": 3, "ZERO_VALUE": 2,
                                  "CURRENCY_NOT_DECLARED": 1, "LOOKS_LIKE_DATE_UNMAPPED": 1},
        "planted": {
            "NULL_REQUIRED": [row_of[(5, 2)], row_of[(1, 6)]], "TYPE_MISMATCH": [row_of[(8, 3)]],
            "RANGE_VIOLATION": [row_of[(9, 5)]], "DATE_INVALID": [row_of[(10, 3)], row_of[(12, 6)]],
            "CATEGORY_NOT_ALLOWED": [row_of[(12, 2)]], "INCONSISTENT_ATTRIBUTE": [row_of[(12, 2)], row_of[(6, 5)]],
            "DUPLICATE_ROW": [dup_row], "DUPLICATE_KEY_CONFLICT": [row_of[(7, 3)], conflict_row],
            "ZERO_VALUE": [row_of[(1, 1)], row_of[(1, 2)]],
            "OUTLIER_must_include": [row_of[(4, 6)]],
            "PERIOD_GAP_entities_first_rows": [row_of[(7, 1)], row_of[(10, 1)], row_of[(11, 1)]],
        },
        "analytics": {"rows_used_in_analysis": n - 3, "rows_excluded": 3, "periods_available": 6,
                      "trend_partial_periods": 4, "revenue_card_missing": 1},
        "outlier_note": ("Peer-group comparison is intentionally not built in Release 1, so whole-dataset IQR also flags "
                         "the large Series B companies. This is expected and is listed here so nobody is surprised."),
    }
    with open(os.path.join(HERE, "saas_company_monthly_expected.json"), "w", encoding="utf-8") as fh:
        json.dump(expected, fh, indent=2)
    return expected


NBFC_HEADERS = ["Customer ID", "Customer Name", "Customer Type", "City", "Branch", "Disbursement Date",
                "Loan Amount (INR)", "Loan Status"]
NBFC_ROWS = [
    ["C001", "Asha Rao", "Retail", "Pune", "B01", "05-06-2026", "250000", "Active"],
    ["C002", "Vikram Shah", "Retail", "Mumbai", "B02", "12-06-2026", "480000", "Active"],
    ["C003", "Meera Iyer", "SME", "Chennai", "B03", "21-07-2026", "900000", "Active"],
    ["C004", "Rohan Das", "Retail", "Kolkata", "B04", "02-07-2026", "310000", "Active"],
    ["C005", "Priya Nair", "Retail", "Kochi", "B05", "15-08-2026", "275000", "Active"],
    ["C006", "Sunil Rao", "SME", "Hyderabad", "B06", "09-08-2026", "1200000", "Active"],
    ["C007", "Anita Joshi", "Retail", "Nagpur", "B07", "30-09-2026", "150000", "Closed"],
    ["C003", "Meera Iyer", "SME", "Chennai", "B03", "21-07-2026", "900000", "Active"],      # exact duplicate (ID + name)
    ["C004", "Rohan Dass", "Retail", "Kolkata", "B04", "02-07-2026", "310000", "Active"],   # same ID, different name
    ["C008", "Priya Nair", "Retail", "Delhi", "B08", "18-09-2026", "400000", "Active"],     # same name, different ID: NOT flagged
    ["C006", "Sunil Rao", "SME", "Hyderabad", "B06", "09-08-2026", "1350000", "Active"],    # same key, different amount
    ["C009", "Kiran Mehta", "Retail", "Surat", "B09", "25-10-2026", "220000", "Active"],
    ["C010", "Farah Khan", "SME", "Lucknow", "B10", "14-10-2026", "640000", "Closed"],
    ["C011", "Dev Patel", "Retail", "Ahmedabad", "B11", "03-11-2026", "330000", "Active"],
]


def nbfc():
    with open(os.path.join(HERE, "nbfc_customers.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(NBFC_HEADERS); w.writerows(NBFC_ROWS)
    n = len(NBFC_ROWS)
    c, v, u = 1.0, 1.0, 1 - 2 / n
    expected = {
        "_note": "Derived by hand. SYNTHETIC customer data. Names/IDs must never appear in issue messages.",
        "row_count": n,
        "quality": {"completeness": 100.0, "validity": 100.0, "uniqueness": round(100 * u, 1),
                    "overall_score": round(100 * (0.40 * c + 0.35 * v + 0.25 * u), 1)},
        "expected_issue_counts": {"DUPLICATE_ROW": 1, "DUPLICATE_KEY_CONFLICT": 3},
        "planted": {"DUPLICATE_ROW": [9], "DUPLICATE_KEY_CONFLICT": [7, 12, 10],
                    "not_flagged_same_name_different_id": [6, 11]},
        "analytics": {"rows_used_in_analysis": n - 3},
    }
    with open(os.path.join(HERE, "nbfc_customers_expected.json"), "w", encoding="utf-8") as fh:
        json.dump(expected, fh, indent=2)
    return expected


if __name__ == "__main__":
    s = saas()
    print("SaaS rows:", s["row_count"], "expected score:", s["quality"]["overall_score"])
    n = nbfc()
    print("NBFC rows:", n["row_count"], "expected score:", n["quality"]["overall_score"])
