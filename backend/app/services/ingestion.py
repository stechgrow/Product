"""Parse uploaded files without changing their original bytes."""

import csv
import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

import openpyxl
from fastapi import HTTPException

from app.core.config import ALLOWED_EXTENSIONS
from app.services.profiling import profile_columns, summarize_columns

try:
    import xlrd
except ImportError:
    xlrd = None


@dataclass
class ParsedDataset:
    names: list[str]
    rows: list[dict[str, Any]]
    header_row_number: int | None = None
    sheets: list[dict[str, Any]] = field(default_factory=list)
    selected_sheet_index: int | None = None


ERROR_CODES = {
    400: "invalid_request",
    404: "not_found",
    409: "conflict",
    413: "file_too_large",
    415: "unsupported_format",
    422: "validation_error",
    500: "internal_error",
    501: "format_unavailable",
    503: "processing_interrupted",
}


def fail(message: str, status_code: int = 422, *, code: str | None = None) -> None:
    raise HTTPException(
        status_code=status_code,
        detail={"code": code or ERROR_CODES.get(status_code, "request_failed"), "message": message},
    )


def validate_extension(extension: str) -> None:
    if extension not in ALLOWED_EXTENSIONS:
        fail("Only CSV, XLS, XLSX, and JSON files are supported.", 415)


def headers(values: list[Any]) -> list[str]:
    names = [str(value) if value is not None else "" for value in values]
    stripped = [name.strip() for name in names]
    if not any(stripped):
        fail("The file must have a header row.")
    if any(not name for name in stripped) or len(stripped) != len(set(stripped)):
        fail("Column headers must be present and unique.")
    return names


def has_values(row: Iterable[Any]) -> bool:
    return any(value is not None and (not isinstance(value, str) or value.strip()) for value in row)


def tabular_data(
    values: Iterable[Iterable[Any]], header_row: int | None, *, trim_sheet_padding: bool = False,
) -> ParsedDataset:
    numbered_rows = enumerate(values, start=1)
    for row_number, row in numbered_rows:
        cells = list(row)
        candidate = has_values(cells) or (not trim_sheet_padding and len(cells) > 1)
        if row_number == header_row or (header_row is None and candidate):
            while trim_sheet_padding and cells and cells[-1] in (None, ""):
                cells.pop()
            names = headers(cells)
            break
    else:
        fail("The file must have a header row.")

    rows = []
    for data_row_number, row in numbered_rows:
        cells = list(row)
        extra = cells[len(names):]
        if extra and (not trim_sheet_padding or has_values(extra)):
            fail(f"Row {data_row_number} has more values than the header row.")
        if has_values(cells):
            rows.append({name: cells[index] if index < len(cells) else None
                         for index, name in enumerate(names)})
    return ParsedDataset(names, rows, row_number)


def read_csv(path: Path, header_row: int | None = None) -> ParsedDataset:
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            return tabular_data(csv.reader(source, strict=True), header_row)
    except UnicodeDecodeError:
        fail("CSV files must use UTF-8 encoding.")
    except csv.Error:
        fail("The CSV file cannot be read.")


def sheet_selection(names: list[str], index: int | None, default_index: int) -> int:
    if index is not None and index >= len(names):
        fail("The selected sheet does not exist.", code="invalid_sheet")
    if not names:
        fail("The workbook has no data sheets.")
    return default_index if index is None else index


def read_xlsx(path: Path, sheet_index: int | None, header_row: int | None) -> ParsedDataset:
    try:
        with path.open("rb") as source:
            workbook = openpyxl.load_workbook(source, read_only=True, data_only=True, keep_links=False)
            try:
                sheets = workbook.worksheets
                names = [sheet.title for sheet in sheets]
                default_index = sheets.index(workbook.active) if workbook.active in sheets else 0
                index = sheet_selection(names, sheet_index, default_index)
                values = (
                    tuple(value.isoformat() if isinstance(value, (date, datetime, time)) else value
                          for value in row)
                    for row in sheets[index].iter_rows(values_only=True)
                )
                parsed = tabular_data(values, header_row, trim_sheet_padding=True)
            finally:
                workbook.close()
    except HTTPException:
        raise
    except Exception:
        fail("The XLSX file cannot be read.")
    parsed.sheets = [{"index": i, "name": name} for i, name in enumerate(names)]
    parsed.selected_sheet_index = index
    return parsed


def read_xls(path: Path, sheet_index: int | None, header_row: int | None) -> ParsedDataset:
    if xlrd is None:
        fail("XLS support needs the xlrd package installed on the server.", 501)
    try:
        workbook = xlrd.open_workbook(str(path), on_demand=True)
        try:
            names = workbook.sheet_names()
            index = sheet_selection(names, sheet_index, 0)
            sheet = workbook.sheet_by_index(index)
            rows = (
                [
                    xlrd.xldate_as_datetime(cell.value, workbook.datemode).isoformat()
                    if cell.ctype == xlrd.XL_CELL_DATE else
                    bool(cell.value) if cell.ctype == xlrd.XL_CELL_BOOLEAN else cell.value
                    for cell in sheet.row(i)
                ]
                for i in range(sheet.nrows)
            )
            parsed = tabular_data(rows, header_row, trim_sheet_padding=True)
        finally:
            workbook.release_resources()
    except HTTPException:
        raise
    except Exception:
        fail("The XLS file cannot be read.")
    parsed.sheets = [{"index": i, "name": name} for i, name in enumerate(names)]
    parsed.selected_sheet_index = index
    return parsed


def reject_nonfinite(value: str) -> None:
    raise ValueError(f"Non-finite JSON number: {value}")


def read_json(path: Path) -> ParsedDataset:
    try:
        content = json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_nonfinite)
        # JSON exponents can overflow even when the token is valid JSON.
        json.dumps(content, allow_nan=False)
    except (ValueError, RecursionError):
        fail("The JSON file is malformed or not UTF-8.")
    if isinstance(content, dict):
        content = content.get("data")
    if not isinstance(content, list) or not all(isinstance(row, dict) for row in content):
        fail("JSON must be an array of objects, or an object with a data array.")
    names = headers(list(dict.fromkeys(key for row in content for key in row)))
    return ParsedDataset(names, [{name: row.get(name) for name in names} for row in content])


def parse_dataset(
    path: Path, extension: str, sheet_index: int | None = None, header_row: int | None = None,
) -> ParsedDataset:
    if extension == ".xlsx":
        return read_xlsx(path, sheet_index, header_row)
    if extension == ".xls":
        return read_xls(path, sheet_index, header_row)
    if sheet_index is not None:
        fail("Sheet selection is only available for Excel files.", code="invalid_sheet")
    if extension == ".csv":
        return read_csv(path, header_row)
    if header_row is not None:
        fail("JSON files do not have a header row.", code="invalid_header_row")
    return read_json(path)


def parse_csv(path: Path) -> list[dict[str, Any]]:
    return read_csv(path).rows


def parse_xlsx(path: Path) -> list[dict[str, Any]]:
    return read_xlsx(path, None, None).rows


def parse_xls(path: Path) -> list[dict[str, Any]]:
    return read_xls(path, None, None).rows


def parse_json(path: Path) -> list[dict[str, Any]]:
    return read_json(path).rows


def columns(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return summarize_columns(profile_columns(list(rows[0]) if rows else [], rows))
