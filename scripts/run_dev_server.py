"""DEV ONLY local server for browsing Swagger UI (/docs) with the sample datasets.

NOT FOR PRODUCTION:
  - Uses in-memory repositories (no database, data resets on restart)
  - Uses header-based test auth defaulting to X-Tenant: t1 and X-Role: admin
  - Uses adapters.dev_mapper (stand-in for the real mapping service)
  - Binds to 127.0.0.1 only

Run from validation_eda_module/:
    python scripts/run_dev_server.py
"""
import os
import sys
from typing import Optional

import pandas as pd
import uvicorn
from fastapi import Header

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from validation_eda.adapters.auth import AuthContext                                     # noqa: E402
from validation_eda.adapters.dev_mapper import map_headers                               # noqa: E402
from validation_eda.adapters.repositories import (DatasetRecord,                         # noqa: E402
                                                  InMemoryDatasetRepository,
                                                  InMemoryResultRepository,
                                                  WorkbookLibraryRepository)
from validation_eda.api.app import create_app                                            # noqa: E402
from validation_eda.config.loader import ConfigRegistry                                  # noqa: E402
from validation_eda.jobs.tasks import InlineJobRunner                                    # noqa: E402
from validation_eda.service import ValidationEdaService                                  # noqa: E402

SD = os.path.join(ROOT, "sample_data")
LIBRARY_PATH = os.path.join(ROOT, "reference", "Stechgrow_Standard_Field_Library_v1.xlsx")
HOST = "127.0.0.1"
PORT = 8000


def header_auth(
    x_tenant: Optional[str] = Header(default="t1"),
    x_role: Optional[str] = Header(default="admin"),
) -> AuthContext:
    return AuthContext(tenant_id=x_tenant or "", user_id="dev-user", role=x_role or "")


def _rec(registry: ConfigRegistry, ds_id: str, df: pd.DataFrame, sub: str, tenant: str = "t1") -> DatasetRecord:
    cfg = registry.get(sub)
    return DatasetRecord(ds_id, tenant, sub, df, map_headers(list(df.columns), cfg))


def build_app():
    registry = ConfigRegistry()
    library = WorkbookLibraryRepository(LIBRARY_PATH)
    saas = pd.read_csv(os.path.join(SD, "saas_company_monthly.csv"), dtype=str, keep_default_na=False)
    nbfc = pd.read_csv(os.path.join(SD, "nbfc_customers.csv"), dtype=str, keep_default_na=False)
    short = saas[saas["Reporting Date"].isin(["30/06/2026", "31/07/2026"])]
    ids_only = saas[["Startup ID", "Startup Name"]]

    ds = InMemoryDatasetRepository()
    for rec in (
        _rec(registry, "saas", saas, "saas_startups"),
        _rec(registry, "nbfc", nbfc, "nbfcs"),
        _rec(registry, "short", short, "saas_startups"),
        _rec(registry, "idsonly", ids_only, "saas_startups"),
        _rec(registry, "empty", pd.DataFrame(columns=["Startup ID", "Reporting Date"]), "saas_startups"),
    ):
        ds.add(rec)

    hc_path = os.path.join(ROOT, "3_healthcare_hospital_demo.csv")
    if os.path.exists(hc_path):
        hc = pd.read_csv(hc_path, dtype=str, keep_default_na=False)
        ds.add(_rec(registry, "healthcare", hc, "hospitals_healthcare_groups"))

    service = ValidationEdaService(ds, InMemoryResultRepository(), registry, library, InlineJobRunner())
    return create_app(service, header_auth)


app = build_app()


def main() -> None:
    print("=" * 68)
    print("  DEV ONLY - NOT FOR PRODUCTION")
    print("  In-memory repositories | Header auth | dev_mapper stand-in")
    print(f"  Swagger UI:        http://{HOST}:{PORT}/docs")
    print("  Default headers:   X-Tenant: t1   X-Role: admin")
    print("  Preloaded datasets: saas, nbfc, short, idsonly, empty, healthcare")
    print("=" * 68)
    uvicorn.run(app, host=HOST, port=PORT)


if __name__ == "__main__":
    main()
