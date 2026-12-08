"""Start the game with ``python -m sqlue``."""

import sys
from pathlib import Path

from sqlue.case_loader import CaseLoadError, load_case
from sqlue.database import CaseDatabase
from sqlue.ui.app import run
from sqlue.ui.info_panel import CaseInfo

# <repo root>/cases/case01, independent of the folder the program is started from.
# This file is <repo root>/sqlue/__main__.py, so parents[1] is the repo root.
CASE_DIR = Path(__file__).resolve().parents[1] / "cases" / "case01"


def main():
    try:
        case = load_case(CASE_DIR)
        db = CaseDatabase(case.schema_sql, case.data_sql)
    except CaseLoadError as error:  # CaseDatabase also raises it when the case SQL fails (#4)
        print(f"Cannot start the game: {error}", file=sys.stderr)
        sys.exit(1)

    try:
        # Give the window only what the player may read: never the answer or solution.
        info = CaseInfo(case.title, case.story, case.clues, db.get_schema())
        run(db, case.answer, info)
    finally:
        db.close()  # also when the window fails, so no connection is left open


if __name__ == "__main__":
    main()
