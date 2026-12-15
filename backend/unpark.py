"""Wake parked tasks: move a card from the Parked lane to Working once the
date written in it arrives.

A card like ``- [ ] Door sensors 12-14-26`` sits in Parked until 2026-12-14
(in OBAN_TZ), then moves to the bottom of Working. Lanes are found by name,
so boards without both lanes are left alone.

Dates inside ``[[wikilinks]]`` and markdown link targets are ignored: note
names often carry their creation date (``[[MDM SLM Lane 12-06-26]]``), which
is not a wake-up date.
"""

import re
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from config import PARK_DATE_REGEX, PARKED_COLUMN, TIMEZONE, UNPARK_COLUMN
from parser import Board
from writer import insert_raw_task, pop_task_from_column

_DATE_RE = re.compile(PARK_DATE_REGEX)
_LINK_RE = re.compile(r"\[\[.*?\]\]|\]\([^)]*\)")


def wake_date(text: str, date_re: re.Pattern = _DATE_RE) -> date | None:
    """Return the last valid date in a task's text, outside links, or None.

    The regex must define named groups ``m``, ``d`` and ``y`` (2- or 4-digit
    year).
    """
    found = None
    for m in date_re.finditer(_LINK_RE.sub(" ", text)):
        year = int(m.group("y"))
        if year < 100:
            year += 2000
        try:
            found = date(year, int(m.group("m")), int(m.group("d")))
        except ValueError:
            continue  # 13-40-26 and friends: not a date
    return found


def _column_index(board: Board, name: str) -> int | None:
    for i, col in enumerate(board.columns):
        if col.name.strip().lower() == name.lower():
            return i
    return None


def due_tasks(board: Board, today: date) -> list[int]:
    """Indexes of Parked tasks whose wake date is today or earlier."""
    parked = _column_index(board, PARKED_COLUMN)
    if parked is None or _column_index(board, UNPARK_COLUMN) is None:
        return []
    due = []
    for i, task in enumerate(board.columns[parked].tasks):
        if task.completed:
            continue
        when = wake_date(task.text)
        if when is not None and when <= today:
            due.append(i)
    return due


def unpark_board(board: Board, filepath: Path, today: date) -> int:
    """Move the board's due Parked tasks to Working. Returns how many moved."""
    due = due_tasks(board, today)
    if not due:
        return 0
    parked = _column_index(board, PARKED_COLUMN)
    working = _column_index(board, UNPARK_COLUMN)
    tasks = board.columns[parked].tasks
    # Pop from the bottom up so earlier indexes stay valid; collect in board order.
    popped: list[tuple[int, str]] = []
    for i in reversed(due):
        raw = pop_task_from_column(filepath, parked, i)
        popped.append((i, raw))
        if not raw.rstrip().endswith(tasks[i].text):
            # The writer counts lines differently from the parser here (e.g. an
            # empty "- [ ]" line): put everything back where it was and leave
            # this board alone.
            for j, line in reversed(popped):
                insert_raw_task(filepath, parked, j, line)
            return 0
    for _, raw in reversed(popped):
        # An index past the end appends after Working's last task.
        insert_raw_task(filepath, working, 10**9, raw)
    return len(due)


def today_local() -> date:
    return datetime.now(ZoneInfo(TIMEZONE)).date()
