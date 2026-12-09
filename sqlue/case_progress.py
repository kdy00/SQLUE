"""Case progression: tracks which case the player is on (issue 15).

This module only decides which case comes next. Reading files is the case
loader's job (issue 3), running queries is the engine's job (issue 4), and the screen
is not touched here. It must not import Tkinter.
"""

from pathlib import Path

from sqlue.case_loader import Case, CaseLoadError, load_case
from sqlue.database import CaseDatabase

DEFAULT_CASES_DIR = Path(__file__).resolve().parent.parent / "cases"
# Fixed order of the game. Folder names must match the folders under cases/.
DEFAULT_CASE_ORDER = ("case01", "case02")


class CaseProgress:
    """Holds the current case and its database, and moves to the next case."""

    def __init__(self, cases_dir=DEFAULT_CASES_DIR, case_order=DEFAULT_CASE_ORDER):
        if not case_order:
            raise ValueError("case_order must contain at least one case")
        self._cases_dir = Path(cases_dir)
        self._order = list(case_order)
        self._index = 0
        self._case, self._db = self._open(self._order[0])

    @property
    def current_case_id(self) -> str:
        return self._order[self._index]

    @property
    def current_case(self) -> Case:
        return self._case

    @property
    def database(self) -> CaseDatabase:
        """The database of the current case. It is replaced by advance()."""
        return self._db

    def has_next(self) -> bool:
        return self._index + 1 < len(self._order)

    def advance(self) -> Case | None:
        """Move to the next case and return it, or return None if there is none.

        If the next case cannot be loaded, CaseLoadError is raised and the
        current case and its database stay unchanged.
        """
        if not self.has_next():
            return None
        # Open the next case first, so a failure leaves the current case intact.
        case, db = self._open(self._order[self._index + 1])
        self._db.close()
        self._index += 1
        self._case, self._db = case, db
        return case

    def close(self) -> None:
        """Close the current database (Python 3.13+ warns about unclosed ones)."""
        self._db.close()

    def _open(self, case_id: str) -> tuple[Case, CaseDatabase]:
        """Load one case and build its database. Errors name the case."""
        try:
            case = load_case(self._cases_dir / case_id)
            db = CaseDatabase(case.schema_sql, case.data_sql)
        except CaseLoadError as exc:
            raise CaseLoadError(f"Case '{case_id}' could not be loaded: {exc}") from exc
        return case, db
    