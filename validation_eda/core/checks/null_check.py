from __future__ import annotations

from ...config.schema import FieldSpec
from .base import CheckContext


def is_missing(value: str, null_tokens) -> bool:
    return value.strip() in null_tokens


def report_missing(ctx: CheckContext, spec: FieldSpec, i: int) -> None:
    """A missing value stays missing. It is never converted to zero."""
    if spec.required:
        ctx.add("NULL_REQUIRED", f"A required value is missing in '{spec.label}'.", spec.name, i)
