import datetime as dt
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from validation_eda.adapters.mapping_input import MappedColumn, MappingInput  # noqa: E402
from validation_eda.adapters.repositories import WorkbookLibraryRepository  # noqa: E402
from validation_eda.config.loader import ConfigRegistry, build_config  # noqa: E402
from validation_eda.core.engine import RunOptions, run_validation  # noqa: E402

AS_OF = dt.date(2026, 12, 18)
LIBRARY_PATH = os.path.join(ROOT, "reference", "Stechgrow_Standard_Field_Library_v1.xlsx")
_registry = None
_library = None


def registry():
    global _registry
    if _registry is None:
        _registry = ConfigRegistry()
    return _registry


def library():
    global _library
    if _library is None:
        _library = WorkbookLibraryRepository(LIBRARY_PATH)
    return _library


def generic_cfg(**over):
    """A tiny made-up sub-sector. Proves the engine has no industry logic."""
    data = {
        "key": "toy", "name": "Toy Sector", "sector": "startups", "min_periods": 3,
        "primary_date_field": "when", "entity_field": "id",
        "fields": [
            {"name": "id", "type": "identifier", "required": True},
            {"name": "name", "type": "text", "role": "name", "required": False},
            {"name": "when", "type": "date", "required": True},
            {"name": "amt", "type": "money", "required": True, "min": 0, "outlier": True, "trend": True},
            {"name": "cat", "type": "category"},
        ],
    }
    for k, v in over.items():
        data[k] = v
    names = {f["name"] for f in data["fields"]}
    if "primary_date_field" not in over and data["primary_date_field"] not in names:
        data["primary_date_field"] = None
    if "entity_field" not in over and data["entity_field"] not in names:
        data["entity_field"] = None
    return build_config(data)


def identity_mapping(df, cfg):
    return MappingInput([MappedColumn(c, c if c in cfg.fields else None,
                                      "auto_mapped" if c in cfg.fields else "unmapped") for c in df.columns])


def run(df, cfg, mapping=None, **opts):
    mapping = mapping or identity_mapping(df, cfg)
    return run_validation(df, mapping, cfg, RunOptions(as_of=opts.pop("as_of", AS_OF), **opts), opts.pop("library", None))


def codes(result, code=None):
    return [i for i in result.issues if code is None or i.issue_code == code]
