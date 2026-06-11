"""Excel persistence for scheduled runs.

One workbook, two sheets — kept deliberately simple so a user scheduling
several topics can see, at a glance, *what they scheduled* (the Schedules sheet)
and *what was produced* (the Generated Content sheet). Writes are guarded by a
lock because multiple scheduled jobs can finish at the same time and openpyxl is
not concurrency-safe.
"""

import os
import shutil
import threading

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_PATH = os.path.join(BASE_DIR, "content_log.xlsx")
_SNAPSHOT = os.path.join(BASE_DIR, "content_log_download.xlsx")

_lock = threading.RLock()

SCHED_SHEET = "Schedules"
CONTENT_SHEET = "Generated Content"

SCHED_HEADERS = [
    "Schedule ID", "Topic", "Tone", "Interval", "Total Runs",
    "Completed", "Status", "Created", "Last Run", "Next Run",
]
CONTENT_HEADERS = [
    "Run #", "Date / Time", "Schedule ID", "Topic", "Tone", "Title",
    "Score", "Rounds", "Words", "Readability", "Meta Description", "Article",
]

_HEADER_FILL = PatternFill("solid", fgColor="1B1B1F")
_HEADER_FONT = Font(bold=True, color="FFFFFF")
_WIDTHS = {
    SCHED_SHEET: [12, 34, 14, 16, 11, 11, 12, 20, 20, 20],
    CONTENT_SHEET: [7, 20, 12, 26, 14, 34, 8, 8, 8, 12, 40, 70],
}


def _style_header(ws):
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(vertical="center")
    for idx, width in enumerate(_WIDTHS.get(ws.title, []), start=1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    ws.freeze_panes = "A2"


def _load():
    """Open the workbook, creating it with styled headers if absent."""
    if os.path.exists(EXCEL_PATH):
        return load_workbook(EXCEL_PATH)
    wb = Workbook()
    sched = wb.active
    sched.title = SCHED_SHEET
    sched.append(SCHED_HEADERS)
    content = wb.create_sheet(CONTENT_SHEET)
    content.append(CONTENT_HEADERS)
    _style_header(sched)
    _style_header(content)
    wb.save(EXCEL_PATH)
    return wb


def _save(wb):
    try:
        wb.save(EXCEL_PATH)
    except PermissionError:
        # Excel (or another app) has the file open and locked on Windows.
        print(
            f"[storage] Could not write {EXCEL_PATH} — it looks open in Excel. "
            "Close it so scheduled results can be logged."
        )


def upsert_schedule(meta: dict):
    """Insert or update the one row representing this schedule."""
    with _lock:
        wb = _load()
        ws = wb[SCHED_SHEET]
        row_values = [
            meta["id"], meta["topic"], meta["tone"], meta["interval_label"],
            meta["total_runs"], meta["completed"], meta["status"],
            meta["created"], meta.get("last_run", ""), meta.get("next_run", ""),
        ]
        target = None
        for row in ws.iter_rows(min_row=2):
            if row[0].value == meta["id"]:
                target = row[0].row
                break
        if target is None:
            ws.append(row_values)
        else:
            for col, value in enumerate(row_values, start=1):
                ws.cell(row=target, column=col, value=value)
        _save(wb)


def append_content(meta: dict, run_no: int, result: dict, timestamp: str):
    """Append one finished article to the Generated Content sheet."""
    with _lock:
        wb = _load()
        ws = wb[CONTENT_SHEET]
        m = result.get("metrics", {})
        ws.append([
            run_no, timestamp, meta["id"], meta["topic"], meta["tone"],
            result.get("title", ""), result.get("score", ""),
            result.get("rounds", ""), m.get("words", ""),
            m.get("readability", ""), result.get("meta", ""),
            result.get("article", ""),
        ])
        last = ws.max_row
        ws.cell(row=last, column=12).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=last, column=11).alignment = Alignment(wrap_text=True, vertical="top")
        _save(wb)


def snapshot_for_download() -> str:
    """Copy the workbook under lock so a download can't clash with a write."""
    with _lock:
        if not os.path.exists(EXCEL_PATH):
            _save(_load())
        shutil.copyfile(EXCEL_PATH, _SNAPSHOT)
    return _SNAPSHOT
