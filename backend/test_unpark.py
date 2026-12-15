from datetime import date

from parser import parse_board
from unpark import due_tasks, unpark_board, wake_date

TODAY = date(2026, 12, 14)

BOARD = """---

kanban-plugin: board

---

## HA - Backlog

- [ ] Something someday 01-01-26


## Parked

- [ ] Door sensors 12-14-26
- [ ] [[Alti Jar]]
- [ ] Joe canyon mount 12-14-27
- [ ] HA onto the NUC [[ESC4000 G4 Server Migration]] 12-01-2026
- [ ] [[MDM SLM TPU and CPU Lane 12-06-26]]
- [x] done already 12-01-26


## Working

- [ ] already working


## Done

**Complete**
- [x] old



%% kanban:settings
```
{"kanban-plugin":"board"}
```
%%
"""


def test_wake_date_formats():
    assert wake_date("Door sensors 12-14-26") == date(2026, 12, 14)
    assert wake_date("thing 1-5-2027") == date(2027, 1, 5)
    assert wake_date("[[FPGA TTS]] 12-14-26") == date(2026, 12, 14)
    # last date wins
    assert wake_date("from 12-01-26 wake 12-20-26") == date(2026, 12, 20)


def test_wake_date_ignores_links_and_non_dates():
    assert wake_date("[[MDM SLM TPU and CPU Lane 12-06-26]]") is None
    assert wake_date("[notes](https://x.test/12-06-26)") is None
    assert wake_date("bad 13-40-26") is None
    assert wake_date("iso 2026-12-14") is None
    assert wake_date("phone 303-555-1212") is None
    assert wake_date("no date") is None


def _write(tmp_path, text):
    p = tmp_path / "Home Automation Kanban.md"
    p.write_text(text, encoding="utf-8")
    return p


def _lane(text, name):
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            on = line[3:].strip() == name
            continue
        if on and line.startswith("- ["):
            out.append(line)
    return out


def test_unpark_moves_only_due_open_tasks(tmp_path):
    p = _write(tmp_path, BOARD)
    board = parse_board(p)
    assert due_tasks(board, TODAY) == [0, 3]

    assert unpark_board(board, p, TODAY) == 2
    text = p.read_text(encoding="utf-8")
    assert _lane(text, "Parked") == [
        "- [ ] [[Alti Jar]]",
        "- [ ] Joe canyon mount 12-14-27",
        "- [ ] [[MDM SLM TPU and CPU Lane 12-06-26]]",
        "- [x] done already 12-01-26",
    ]
    assert _lane(text, "Working") == [
        "- [ ] already working",
        "- [ ] Door sensors 12-14-26",
        "- [ ] HA onto the NUC [[ESC4000 G4 Server Migration]] 12-01-2026",
    ]
    # the rest of the file is untouched
    assert "%% kanban:settings" in text and "- [x] old" in text

    # idempotent
    assert unpark_board(parse_board(p), p, TODAY) == 0


def test_not_due_yet(tmp_path):
    p = _write(tmp_path, BOARD)
    assert unpark_board(parse_board(p), p, date(2026, 11, 30)) == 0
    assert p.read_text(encoding="utf-8") == BOARD


def test_board_without_working_lane_is_left_alone(tmp_path):
    p = _write(tmp_path, BOARD.replace("## Working", "## Doing"))
    before = p.read_text(encoding="utf-8")
    assert unpark_board(parse_board(p), p, TODAY) == 0
    assert p.read_text(encoding="utf-8") == before


def test_empty_working_lane(tmp_path):
    p = _write(tmp_path, BOARD.replace("- [ ] already working\n", ""))
    assert unpark_board(parse_board(p), p, TODAY) == 2
    text = p.read_text(encoding="utf-8")
    assert _lane(text, "Working") == [
        "- [ ] Door sensors 12-14-26",
        "- [ ] HA onto the NUC [[ESC4000 G4 Server Migration]] 12-01-2026",
    ]
    # still parses as the same board
    assert [c.name for c in parse_board(p).columns] == ["HA - Backlog", "Parked", "Working", "Done"]
