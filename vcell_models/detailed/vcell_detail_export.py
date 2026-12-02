"""Write the detailed VCell CSV tables, workbook, and extraction reports."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from vcell_detail_config import (
    AUDIT_HEADERS,
    MODEL_METADATA_HEADERS,
    OUTPUT_DIR,
    PUBLICATION_HEADERS,
    SBML_HEADERS,
    WORKBOOK_NAME,
)


TABLE_HEADERS = {
    **SBML_HEADERS,
    "Model Metadata": MODEL_METADATA_HEADERS,
    "Linked Publications": PUBLICATION_HEADERS,
    "Model Audit": AUDIT_HEADERS,
}


def _cell_value(value: Any) -> Any:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value


def _write_csv(path: Path, headers: list[str], rows: list[Any]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        for row in rows:
            if isinstance(row, dict):
                writer.writerow([
                    _cell_value(row.get(header, "")) for header in headers
                ])
            else:
                writer.writerow([_cell_value(value) for value in row])


def _add_sheet(workbook: Workbook, title: str, headers: list[str],
               rows: list[Any]) -> None:
    sheet = workbook.create_sheet(title)
    sheet.append(headers)
    for row in rows:
        if isinstance(row, dict):
            sheet.append([
                _cell_value(row.get(header, "")) for header in headers
            ])
        else:
            sheet.append([_cell_value(value) for value in row])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="17365D")
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    for column in sheet.columns:
        letter = get_column_letter(column[0].column)
        width = min(
            55,
            max(12, max(
                (len(str(cell.value or "")) for cell in column[:200]),
                default=12,
            ) + 2),
        )
        sheet.column_dimensions[letter].width = width


def write_outputs(tables: dict[str, list[Any]], report: dict[str, Any],
                  audit: list[dict[str, Any]]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, headers in TABLE_HEADERS.items():
        filename = name.lower().replace(" ", "_") + ".csv"
        _write_csv(OUTPUT_DIR / filename, headers, tables.get(name, []))

    (OUTPUT_DIR / "extraction_readme.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    (OUTPUT_DIR / "model_audit.json").write_text(
        json.dumps(audit, indent=2), encoding="utf-8"
    )

    workbook = Workbook()
    readme = workbook.active
    readme.title = "Read me"
    readme.append(["Field", "Value"])
    for key, value in report.items():
        readme.append([key, _cell_value(value)])
    readme.freeze_panes = "A2"
    readme.column_dimensions["A"].width = 34
    readme.column_dimensions["B"].width = 110
    for cell in readme[1]:
        cell.fill = PatternFill("solid", fgColor="17365D")
        cell.font = Font(color="FFFFFF", bold=True)
    for row in readme.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")

    for name, headers in TABLE_HEADERS.items():
        _add_sheet(workbook, name, headers, tables.get(name, []))

    result = OUTPUT_DIR / WORKBOOK_NAME
    workbook.save(result)
    return result
