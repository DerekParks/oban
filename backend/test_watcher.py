"""The file watcher keeps _boards in step with saves done by temp-file rename.

Syncthing and Obsidian save by writing a temp file and renaming it over the
board, which watchdog reports as a move. The watcher used to ignore moves, so
a board went stale, or vanished when the save also produced a delete event.
"""

import asyncio
import os
import threading
import time

import pytest
from watchdog.observers import Observer

import main

BOARD = """---

kanban-plugin: board

---

## Inbox

- [ ] {task}


## Triaged



## Done

"""


def _wait_for(cond, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if cond():
            return True
        time.sleep(0.05)
    return False


@pytest.fixture
def watched(tmp_path):
    main._boards.clear()
    main._board_files.clear()
    main._last_api_write = 0
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(target=loop.run_forever, daemon=True)
    loop_thread.start()
    handler = main.KanbanFileHandler(loop)
    observer = Observer()
    observer.schedule(handler, str(tmp_path), recursive=False)
    observer.start()
    yield tmp_path
    observer.stop()
    observer.join()
    if handler._timer is not None:
        handler._timer.cancel()
    loop.call_soon_threadsafe(loop.stop)
    loop_thread.join()
    loop.close()
    main._boards.clear()
    main._board_files.clear()


def _task(name):
    board = main._boards.get(name)
    return board.columns[0].tasks[0].text if board else None


def _atomic_save(path, text):
    tmp = path.with_name(f".syncthing.{path.name}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def test_rename_over_board_updates_it(watched):
    path = watched / "Inbox.md"
    path.write_text(BOARD.format(task="first"), encoding="utf-8")
    assert _wait_for(lambda: _task("Inbox") == "first")

    _atomic_save(path, BOARD.format(task="second"))
    assert _wait_for(lambda: _task("Inbox") == "second")


def test_delete_then_rename_in_keeps_board(watched):
    path = watched / "Inbox.md"
    path.write_text(BOARD.format(task="first"), encoding="utf-8")
    assert _wait_for(lambda: _task("Inbox") == "first")

    path.unlink()
    _atomic_save(path, BOARD.format(task="second"))
    assert _wait_for(lambda: _task("Inbox") == "second")
    time.sleep(1.0)  # past the debounce: nothing later drops it
    assert _task("Inbox") == "second"


def test_rename_board_away_removes_it(watched):
    path = watched / "Inbox Kanban.md"
    path.write_text(BOARD.format(task="first"), encoding="utf-8")
    assert _wait_for(lambda: "Inbox" in main._boards)

    os.replace(path, watched / "Triage.md")
    assert _wait_for(lambda: "Triage" in main._boards and "Inbox" not in main._boards)
