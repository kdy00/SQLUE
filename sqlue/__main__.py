"""Start the game with ``python -m sqlue``."""

import sys

from sqlue.case_loader import CaseLoadError
from sqlue.case_progress import CaseProgress
from sqlue.ui.app import run


def main():
    try:
        progress = CaseProgress()  # opens the first case; the case order lives in case_progress.py
    except CaseLoadError as error:
        print(f"Cannot start the game: {error}", file=sys.stderr)
        sys.exit(1)

    try:
        run(progress)
    finally:
        progress.close()  # also when the window fails, so no connection is left open


if __name__ == "__main__":
    main()