"""Derive the frontend profile from a parsed dataset."""

from __future__ import annotations

import json
import math
import re
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.services.ingestion import ParsedDataset

INTEGER = re.compile(r"[+-]?[0-9]+")
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[+-]?[0-9]+)?", re.IGNORECASE)
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ].+)?")
CURRENCIES = {"inr": "INR", "rs": "INR", "usd": "USD", "eur": "EUR", "gbp": "GBP"}
UNITS = {
    "lakh": "lakh", "lakhs": "lakh", "crore": "crore", "crores": "crore",
    "thousand": "thousand", "million": "million", "billion": "billion",
    "percent": "percent", "pct": "percent", "kg": "kg", "km": "km",
    "hours": "hours", "days": "days",
}


def normalized_header(name: str) -> str:
    return "_".join(re.findall(r"[^\W_]+", name.casefold()))


def iso_day(value: str) -> str | None:
    if not ISO_DATE.fullmatch(value):
        return None
    try:
        if len(value) == 10:
            return date.fromisoformat(value).isoformat()
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def number(value: str) -> int | float | None:
    if not NUMBER.fullmatch(value):
        return None
    try:
        if INTEGER.fullmatch(value):
            return int(value)
        decimal = float(value)
        return decimal if math.isfinite(decimal) else None
    except ValueError:
        return None


def infer(values: list[Any]) -> tuple[str, list[Any]]:
    if not values:
        return "string", []
    labels = [str(value).strip() for value in values]
    if all(label.casefold() in {"true", "false"} for label in labels):
        return "boolean", []
    numbers = [number(label) for label in labels]
    if all(value is not None for value in numbers):
        kind = "integer" if all(type(value) is int for value in numbers) else "number"
        return kind, numbers
    dates = [iso_day(label) for label in labels]
    if all(value is not None for value in dates):
        return "date", dates
    return "string", []


def profile_columns(names: list[str], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for name in names:
        values = [row.get(name) for row in rows]
        filled = [value for value in values
                  if value is not None and (not isinstance(value, str) or value.strip())]
        kind, comparable = infer(filled)
        distinct = set()
        samples = []
        for value in filled:
            key = json.dumps(value, sort_keys=True, ensure_ascii=False)
            if key not in distinct and len(samples) < 5:
                samples.append(value)
            distinct.add(key)
        normalized = normalized_header(name)
        tokens = normalized.split("_")
        currency = next((CURRENCIES[token] for token in tokens if token in CURRENCIES), None)
        unit = next((UNITS[token] for token in tokens if token in UNITS), None)
        if "%" in name:
            unit = "percent"
        null_count = len(values) - len(filled)
        numeric = kind in {"integer", "number"}
        result.append({
            "name": name,
            "normalized_name": normalized,
            "inferred_type": kind,
            "null_count": null_count,
            "null_percentage": round(100 * null_count / len(values), 2) if values else 0.0,
            "distinct_count": len(distinct),
            "sample_values": samples,
            "min": min(comparable) if numeric else None,
            "max": max(comparable) if numeric else None,
            "date_min": min(comparable) if kind == "date" else None,
            "date_max": max(comparable) if kind == "date" else None,
            "unit": unit,
            "currency": currency,
        })
    return result


def summarize_columns(columns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    keys = ("name", "inferred_type", "null_count")
    return [{key: column[key] for key in keys} for column in columns]


def build_profile(dataset_id: str, parsed: ParsedDataset, refreshed_at: str) -> dict[str, Any]:
    return {
        "dataset_id": dataset_id,
        "row_count": len(parsed.rows),
        "columns": profile_columns(parsed.names, parsed.rows),
        "warnings": [] if parsed.rows else ["The file has headers but no data rows."],
        "sheets": parsed.sheets,
        "selected_sheet_index": parsed.selected_sheet_index,
        "header_row_number": parsed.header_row_number,
        "last_refreshed_at": refreshed_at,
    }
