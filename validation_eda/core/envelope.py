"""Common response envelope and JSON sanitising (no NaN/Infinity ever leaves the module)."""
from __future__ import annotations

import datetime as _dt
import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

STATUSES = ("available", "unavailable", "insufficient_data", "error")


def sanitize(obj: Any) -> Any:
    """Recursively convert numpy/pandas/date types to plain JSON types; NaN/inf -> None."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return {str(k): sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize(v) for v in obj]
    if isinstance(obj, (set, frozenset)):
        return sorted(sanitize(v) for v in obj)
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        return None if (math.isnan(f) or math.isinf(f)) else f
    if obj is pd.NaT:
        return None
    if isinstance(obj, (pd.Timestamp, _dt.datetime)):
        return obj.date().isoformat() if obj.time() == _dt.time(0) else obj.isoformat()
    if isinstance(obj, _dt.date):
        return obj.isoformat()
    if isinstance(obj, pd.Period):
        return str(obj)
    if hasattr(obj, "to_dict") and callable(obj.to_dict):
        return sanitize(obj.to_dict())
    return obj


def envelope(status: str = "available", data: Any = None, reason_code: Optional[str] = None,
             reason: Optional[str] = None, meta: Optional[Dict[str, Any]] = None,
             warnings: Optional[List[Dict[str, Any]]] = None,
             recommendations: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    if status not in STATUSES:
        raise ValueError(f"Bad status: {status}")
    if status == "available" and reason_code:
        raise ValueError("An available response must not carry a reason_code")
    return sanitize({
        "status": status,
        "reason_code": reason_code,
        "reason": reason,
        "data": data,
        "meta": meta or {},
        "warnings": warnings or [],
        "recommendations": recommendations or [],
    })


def component(status: str, reason_code: Optional[str] = None, reason: Optional[str] = None, **fields: Any) -> Dict[str, Any]:
    """A card/chart/table inside `data`, each with its own status and reason."""
    if status not in STATUSES:
        raise ValueError(f"Bad status: {status}")
    out = {"status": status}
    if status != "available":
        out["reason_code"] = reason_code
        out["reason"] = reason
    out.update(fields)
    return sanitize(out)
