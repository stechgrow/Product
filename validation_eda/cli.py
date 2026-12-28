"""Command line: validate a CSV and write a JSON report.

    python -m validation_eda.cli validate --file sample_data/saas_company_monthly.csv --sub-sector saas_startups \
        --as-of 2026-12-18 --out report.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date

import pandas as pd

from .adapters.dev_mapper import map_headers
from .adapters.repositories import WorkbookLibraryRepository
from .analytics import summary
from .config.loader import ConfigRegistry
from .core.engine import EmptyDatasetError, RunOptions, run_validation
from .core.envelope import sanitize

DEFAULT_LIBRARY = os.environ.get("STECHGROW_LIBRARY_XLSX", os.path.join(os.path.dirname(__file__), "..", "reference",
                                                                        "Stechgrow_Standard_Field_Library_v1.xlsx"))


def validate_file(path: str, sub_sector: str, as_of: date = None, declared_currency: str = None, library_path: str = None):
    reg = ConfigRegistry()
    cfg = reg.get(sub_sector)
    if path.lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(path, dtype=str, keep_default_na=False)
    else:
        df = pd.read_csv(path, dtype=str, keep_default_na=False)
    lib = WorkbookLibraryRepository(library_path) if library_path and os.path.exists(library_path) else None
    opts = RunOptions(as_of=as_of or date.today(), declared_currency=declared_currency)
    return run_validation(df, map_headers(list(df.columns), cfg), cfg, opts, lib)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="validation_eda.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--file", required=True)
    v.add_argument("--sub-sector", required=True)
    v.add_argument("--as-of")
    v.add_argument("--declared-currency")
    v.add_argument("--library", default=DEFAULT_LIBRARY)
    v.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        res = validate_file(a.file, a.sub_sector, date.fromisoformat(a.as_of) if a.as_of else None,
                            a.declared_currency, a.library)
    except EmptyDatasetError:
        print("The file has no data rows.", file=sys.stderr)
        return 2
    report = sanitize({
        "sub_sector": res.sub_sector, "row_count": res.row_count, "quality": res.quality,
        "issue_counts": res.issue_counts(), "issues": [i.to_dict() for i in res.issues],
        "duplicates": res.duplicates, "outliers": res.outliers, "periods": res.periods,
        "kpi_readiness": res.readiness, "recommendations": res.recommendations,
        "analysis_summary": summary.analysis_summary(res),
    })
    q = res.quality
    print(f"Rows: {res.row_count}  Score: {q['overall_score']} ({q['band']})  Issues: {res.issue_counts()['total']}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
        print(f"Report written to {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
