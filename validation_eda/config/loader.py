"""Load and validate configuration: common.yaml -> sectors/<sector>.yaml -> sub_sectors/<key>.yaml.

Adding a sub-sector = adding one YAML file in sub_sectors/ (or any extra directory). No code change.
"""
from __future__ import annotations

import copy
import datetime as _dt
import os
from typing import Any, Dict, List, Optional

import yaml

from .schema import (AnalyticsConfig, ConfigError, DuplicateConfig, FieldSpec, OutlierConfig, QualityConfig,
                     ReadinessConfig, SubSectorConfig, DEFAULT_ROLE, NUMERIC_TYPES, ROLES, TYPES)

_HERE = os.path.dirname(os.path.abspath(__file__))
TOP_LEVEL_KEYS = {
    "key", "name", "sector", "library_industry", "locale", "dayfirst", "flag_ambiguous_dates", "min_date",
    "allow_future_dates", "min_periods", "period_frequency", "primary_date_field", "entity_field", "null_tokens",
    "fields", "duplicate", "outliers", "quality", "readiness", "analytics", "consistency", "recommendations",
}
FIELD_KEYS = set(FieldSpec.__dataclass_fields__.keys())


def _read(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    return data


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if k == "fields":
            existing = {f["name"]: f for f in out.get("fields", [])}
            order = [f["name"] for f in out.get("fields", [])]
            for f in v or []:
                if f["name"] in existing:
                    existing[f["name"]] = {**existing[f["name"]], **f}
                else:
                    existing[f["name"]] = f
                    order.append(f["name"])
            out["fields"] = [existing[n] for n in order]
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _build_field(raw: Dict[str, Any]) -> FieldSpec:
    unknown = set(raw) - FIELD_KEYS
    if unknown:
        raise ConfigError(f"field {raw.get('name')}: unknown keys {sorted(unknown)}")
    if "name" not in raw or "type" not in raw:
        raise ConfigError(f"field needs name and type: {raw}")
    if raw["type"] not in TYPES:
        raise ConfigError(f"field {raw['name']}: bad type {raw['type']}")
    spec = FieldSpec(**raw)
    spec.role = spec.role or DEFAULT_ROLE[spec.type]
    if spec.role not in ROLES:
        raise ConfigError(f"field {spec.name}: bad role {spec.role}")
    spec.label = spec.label or spec.name.replace("_", " ").title()
    if spec.min is not None and spec.max is not None and spec.min > spec.max:
        raise ConfigError(f"field {spec.name}: min > max")
    if spec.agg not in ("sum", "mean"):
        raise ConfigError(f"field {spec.name}: agg must be sum or mean")
    return spec


def build_config(data: Dict[str, Any]) -> SubSectorConfig:
    unknown = set(data) - TOP_LEVEL_KEYS
    if unknown:
        raise ConfigError(f"unknown config keys: {sorted(unknown)}")
    for need in ("key", "name", "sector"):
        if not data.get(need):
            raise ConfigError(f"missing '{need}'")
    min_date = data.get("min_date", _dt.date(2000, 1, 1))
    if isinstance(min_date, str):
        min_date = _dt.date.fromisoformat(min_date)
    fields = {}
    for raw in data.get("fields", []):
        spec = _build_field(raw)
        if spec.name in fields:
            raise ConfigError(f"duplicate field {spec.name}")
        fields[spec.name] = spec

    cfg = SubSectorConfig(
        key=data["key"], name=data["name"], sector=data["sector"],
        library_industry=data.get("library_industry", ""), locale=data.get("locale", "IN"),
        dayfirst=bool(data.get("dayfirst", True)), flag_ambiguous_dates=bool(data.get("flag_ambiguous_dates", False)),
        min_date=min_date, allow_future_dates=bool(data.get("allow_future_dates", False)),
        min_periods=int(data.get("min_periods", 3)), period_frequency=data.get("period_frequency", "month"),
        primary_date_field=data.get("primary_date_field"), entity_field=data.get("entity_field"),
        null_tokens=list(data.get("null_tokens", [""])), fields=fields,
        duplicate=DuplicateConfig(**(data.get("duplicate") or {})),
        outliers=OutlierConfig(**(data.get("outliers") or {})),
        quality=QualityConfig(**(data.get("quality") or {})),
        readiness=ReadinessConfig(**(data.get("readiness") or {})),
        analytics=AnalyticsConfig(**(data.get("analytics") or {})),
        consistency=list(data.get("consistency") or []),
        recommendations=list(data.get("recommendations") or []),
    )
    _validate(cfg)
    return cfg


def _validate(cfg: SubSectorConfig) -> None:
    w = cfg.quality.weights
    if set(w) != {"completeness", "validity", "uniqueness"}:
        raise ConfigError("quality.weights must have completeness, validity, uniqueness")
    if abs(sum(w.values()) - 1.0) > 1e-9 or any(v < 0 for v in w.values()):
        raise ConfigError("quality.weights must be non-negative and sum to 1")
    if cfg.min_periods < 1:
        raise ConfigError("min_periods must be >= 1")
    if cfg.period_frequency != "month":
        raise ConfigError("only period_frequency 'month' is supported in Release 1")
    if cfg.outliers.method != "iqr":
        raise ConfigError("only outliers.method 'iqr' is supported in Release 1")
    if cfg.primary_date_field:
        f = cfg.fields.get(cfg.primary_date_field)
        if not f or f.type != "date":
            raise ConfigError("primary_date_field must name a date field")
    if cfg.entity_field and cfg.entity_field not in cfg.fields:
        raise ConfigError("entity_field is not a defined field")
    for k in cfg.duplicate.key:
        if k != "period" and k not in cfg.fields:
            raise ConfigError(f"duplicate.key field {k} is not defined")
        if k == "period" and not cfg.primary_date_field:
            raise ConfigError("duplicate.key uses 'period' but no primary_date_field is set")
    if cfg.duplicate.identifier_field and cfg.duplicate.identifier_field not in cfg.fields:
        raise ConfigError("duplicate.identifier_field is not a defined field")
    for c in cfg.consistency:
        if c.get("identifier") not in cfg.fields or any(f not in cfg.fields for f in c.get("fields", [])):
            raise ConfigError("consistency entries must reference defined fields")


class ConfigRegistry:
    """Loads every sub-sector found in one or more directories."""

    def __init__(self, extra_dirs: Optional[List[str]] = None, base_dir: str = _HERE):
        self.base_dir = base_dir
        self._configs: Dict[str, SubSectorConfig] = {}
        self._common = _read(os.path.join(base_dir, "common.yaml"))
        for d in [os.path.join(base_dir, "sub_sectors")] + list(extra_dirs or []):
            self._load_dir(d)

    def _sector(self, sector: str) -> Dict[str, Any]:
        path = os.path.join(self.base_dir, "sectors", f"{sector}.yaml")
        if not os.path.exists(path):
            raise ConfigError(f"unknown sector '{sector}' (no {path})")
        return _read(path)

    def _load_dir(self, directory: str) -> None:
        if not os.path.isdir(directory):
            return
        for fn in sorted(os.listdir(directory)):
            if fn.endswith((".yaml", ".yml")):
                raw = _read(os.path.join(directory, fn))
                merged = _merge(_merge(self._common, self._sector(raw.get("sector", ""))), raw)
                cfg = build_config(merged)
                if cfg.key in self._configs:
                    raise ConfigError(f"duplicate sub-sector key {cfg.key}")
                self._configs[cfg.key] = cfg

    def get(self, key: str) -> SubSectorConfig:
        if key not in self._configs:
            raise KeyError(key)
        return self._configs[key]

    def keys(self) -> List[str]:
        return sorted(self._configs)

    def sectors(self) -> List[str]:
        d = os.path.join(self.base_dir, "sectors")
        return sorted(fn[:-5] for fn in os.listdir(d) if fn.endswith(".yaml"))
