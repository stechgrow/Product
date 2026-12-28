"""Cell parsing: numbers (with currency / scale / percent), dates (locale aware), header hints.

Rules:
* Nothing is guessed silently. A value that cannot be parsed returns ok=False.
* Scale words (lakh, crore, ...) are RECORDED, never multiplied into the value.
* Currency symbols are a detection heuristic and are reported with their source.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Dict, Optional

_CUR = r"(?:₹|Rs\.?|INR|USD|EUR|GBP|AED|SGD|\$|€|£)"
_NUM = r"(?:\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
_SCALE = r"(?:lakhs?|lacs?|crores?|cr|thousand|million|billion|k)"

NUM_RE = re.compile(
    rf"^\s*(?P<neg1>-)?\s*(?P<cur1>{_CUR})?\s*(?P<neg2>-)?\s*(?P<paren>\()?\s*(?P<cur1b>{_CUR})?\s*"
    rf"(?P<num>{_NUM})\s*(?P<scale>{_SCALE})?\s*(?P<pct>%)?\s*(?P<cur2>{_CUR})?\s*\)?\s*$",
    re.IGNORECASE,
)

CURRENCY_CODES = {
    "₹": "INR", "rs": "INR", "rs.": "INR", "inr": "INR",
    "$": "USD", "usd": "USD", "€": "EUR", "eur": "EUR", "£": "GBP", "gbp": "GBP",
    "aed": "AED", "sgd": "SGD",
}
SCALE_NAMES = {
    "lakh": "lakh", "lakhs": "lakh", "lac": "lakh", "lacs": "lakh",
    "crore": "crore", "crores": "crore", "cr": "crore",
    "thousand": "thousand", "thousands": "thousand", "k": "thousand",
    "million": "million", "millions": "million", "billion": "billion", "billions": "billion",
}


@dataclass
class ParsedNumber:
    ok: bool
    value: Optional[float] = None
    currency: Optional[str] = None
    scale: Optional[str] = None
    percent: bool = False


def _currency(token: Optional[str]) -> Optional[str]:
    return CURRENCY_CODES.get(token.lower()) if token else None


def parse_number(raw: str) -> ParsedNumber:
    m = NUM_RE.match(raw or "")
    if not m:
        return ParsedNumber(False)
    value = float(m.group("num").replace(",", ""))
    if m.group("neg1") or m.group("neg2") or m.group("paren"):
        value = -value
    cur = _currency(m.group("cur1") or m.group("cur1b") or m.group("cur2"))
    scale = SCALE_NAMES.get(m.group("scale").lower()) if m.group("scale") else None
    return ParsedNumber(True, value, cur, scale, bool(m.group("pct")))


def parse_boolean(raw: str) -> Optional[bool]:
    s = (raw or "").strip().lower()
    if s in ("true", "yes", "y", "1", "t"):
        return True
    if s in ("false", "no", "n", "0", "f"):
        return False
    return None


_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


@dataclass
class ParsedDate:
    ok: bool
    value: Optional[date] = None
    status: str = "invalid"        # ok | invalid | ambiguous
    month_level: bool = False      # value came without a day (e.g. 2026-05)
    reason: str = ""


def _mk(y: int, m: int, d: int, **kw) -> ParsedDate:
    try:
        return ParsedDate(True, date(y, m, d), "ok", **kw)
    except ValueError:
        return ParsedDate(False, None, "invalid", reason="not a real calendar date")


def parse_date(raw: str, dayfirst: bool = True, flag_ambiguous: bool = False) -> ParsedDate:
    s = (raw or "").strip()
    if not s:
        return ParsedDate(False, None, "invalid", reason="empty")
    # strip a trailing time portion
    s = re.sub(r"[T\s]\d{1,2}:\d{2}(:\d{2}(\.\d+)?)?\s*(Z|[+-]\d{2}:?\d{2})?$", "", s).strip()

    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})(?:[-/.](\d{1,2}))?", s)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), m.group(3)
        return _mk(y, mo, int(d) if d else 1, month_level=d is None)

    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if flag_ambiguous and a <= 12 and b <= 12 and a != b:
            return ParsedDate(False, None, "ambiguous", reason="can be read as day-first or month-first")
        day, month = (a, b) if dayfirst else (b, a)
        return _mk(y, month, day)

    if re.fullmatch(r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2}", s):
        return ParsedDate(False, None, "invalid", reason="two-digit year; use four digits")

    m = re.fullmatch(r"(\d{1,2})[\s\-/]+([A-Za-z]{3,9})[\s\-/,]+(\d{4})", s)
    if m and m.group(2)[:3].lower() in _MONTHS:
        return _mk(int(m.group(3)), _MONTHS[m.group(2)[:3].lower()], int(m.group(1)))
    m = re.fullmatch(r"([A-Za-z]{3,9})\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m.group(1)[:3].lower() in _MONTHS:
        return _mk(int(m.group(3)), _MONTHS[m.group(1)[:3].lower()], int(m.group(2)))
    m = re.fullmatch(r"([A-Za-z]{3,9})[\s\-/]+(\d{4})", s)
    if m and m.group(1)[:3].lower() in _MONTHS:
        return _mk(int(m.group(2)), _MONTHS[m.group(1)[:3].lower()], 1, month_level=True)
    return ParsedDate(False, None, "invalid", reason="unrecognised date format")


_HDR_CUR = re.compile(r"(₹|\$|€|£|\b(?:inr|usd|eur|gbp|aed|sgd)\b|\brs\.?(?=\W|$))", re.I)
_HDR_SCALE = re.compile(r"\b(lakhs?|lacs?|crores?|cr|thousands?|millions?|billions?)\b", re.I)
_HDR_UNIT = re.compile(r"(%|\bpercent\b|\b(?:kg|kgs|litres?|liters?|hours?|hrs|days|months|minutes|mins|units|pcs)\b)", re.I)


def header_hints(header: str) -> Dict[str, Optional[str]]:
    h = header or ""
    cm, sm, um = _HDR_CUR.search(h), _HDR_SCALE.search(h), _HDR_UNIT.search(h)
    unit = None
    if um:
        u = um.group(1).lower()
        unit = "percent" if u in ("%", "percent") else u
    return {
        "currency": _currency(cm.group(1)) if cm else None,
        "scale": SCALE_NAMES.get(sm.group(1).lower()) if sm else None,
        "unit": unit,
    }


def norm_text(value: str, casefold: bool = False) -> str:
    s = re.sub(r"\s+", " ", (value or "").strip())
    return s.casefold() if casefold else s
