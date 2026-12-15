import json
import os
from pathlib import Path

from dotenv import load_dotenv

_root = Path(__file__).resolve().parent.parent
load_dotenv(_root / ".env")

VAULT_DIR = Path(os.environ.get("OBAN_VAULT_DIR", "."))
KANBAN_DIR = Path(os.environ.get("OBAN_KANBAN_DIR", str(VAULT_DIR / "kanbans")))
OBSIDIAN_VAULT = os.environ.get("OBAN_OBSIDIAN_VAULT", "")
DEFAULT_DASHBOARD_COLUMN = int(os.environ.get("OBAN_DEFAULT_COLUMN", "1"))
PINNED_BOARD = os.environ.get("OBAN_PINNED_BOARD", "")
STRIP_SUFFIX = os.environ.get("OBAN_STRIP_SUFFIX", " Kanban")
WIP_LIMIT = int(os.environ.get("OBAN_WIP_LIMIT", "15"))

# Parked tasks move to the unpark lane once the date in their text arrives.
# The regex needs named groups m, d, y (2- or 4-digit year).
PARKED_COLUMN = os.environ.get("OBAN_PARKED_COLUMN", "Parked")
UNPARK_COLUMN = os.environ.get("OBAN_UNPARK_COLUMN", "Working")
PARK_DATE_REGEX = os.environ.get(
    "OBAN_PARK_DATE_REGEX",
    r"(?<![\d-])(?P<m>\d{1,2})-(?P<d>\d{1,2})-(?P<y>\d{4}|\d{2})(?![\d-])",
)
UNPARK_INTERVAL = int(os.environ.get("OBAN_UNPARK_INTERVAL", "900"))  # seconds
TIMEZONE = os.environ.get("OBAN_TZ", "UTC")

# Per-board column overrides: { "Board Name": column_index }
# Loaded from oban.boards.json if it exists
_boards_config_path = _root / "oban.boards.json"
BOARD_COLUMNS: dict[str, int] = {}
if _boards_config_path.is_file():
    BOARD_COLUMNS = json.loads(_boards_config_path.read_text(encoding="utf-8"))


def dashboard_column_for(board_name: str) -> int:
    """Return the dashboard column index for a given board."""
    return BOARD_COLUMNS.get(board_name, DEFAULT_DASHBOARD_COLUMN)
