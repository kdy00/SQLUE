"""Case loader: reads one case folder into a single Case object.

This module only reads files. It does not run SQL (Issue #4), check answers
(Issue #5), or know anything about the UI (Issues #6, #7). It must not import
Tkinter so that it can be tested without opening a window.
"""

import json
from dataclasses import dataclass
from pathlib import Path

# Files every case folder must contain.
REQUIRED_FILES = ("case.json", "schema.sql", "data.sql", "solution.sql")
# Keys every case.json must contain.
REQUIRED_KEYS = ("title", "story", "clues", "answer")
# Keys that must be non-empty strings, at the top level and inside each clue.
_TEXT_KEYS = ("title", "story", "answer")
_CLUE_KEYS = ("title", "text")


class CaseLoadError(Exception):
    """Raised when a case folder cannot be loaded.

    The message always says what is wrong (folder, file, or key name).
    """


@dataclass(frozen=True)
class Clue:
    """One evidence clue shown to the player (e.g. a witness statement)."""

    title: str
    text: str


@dataclass(frozen=True)
class Case:
    """Everything the rest of the program needs to know about one case."""

    title: str
    story: str
    clues: tuple[Clue, ...]
     # The culprit's name, exactly as in students.name. Must NOT be shown to the player.
    answer: str
    schema_sql: str
    data_sql: str
    # Reference answer query. Must NOT be shown to the player.
    solution_sql: str


def load_case(case_dir: str | Path) -> Case:
    """Read a case folder (e.g. ``cases/case01``) and return a Case.

    Raises CaseLoadError if the folder or a required file is missing, or if
    case.json is not valid.
    """
    folder = Path(case_dir)

    if not folder.is_dir():
        raise CaseLoadError(f"Case folder not found: {folder}")

    missing = [name for name in REQUIRED_FILES if not (folder / name).is_file()]
    if missing:
        raise CaseLoadError(
            f"Case folder {folder} is missing required file(s): "
            + ", ".join(missing)
        )

    meta = _parse_case_json(_read_text(folder / "case.json"))

    return Case(
        title=meta["title"],
        story=meta["story"],
        clues=tuple(Clue(title=c["title"], text=c["text"]) for c in meta["clues"]),
        answer=meta["answer"],
        schema_sql=_read_text(folder / "schema.sql"),
        data_sql=_read_text(folder / "data.sql"),
        solution_sql=_read_text(folder / "solution.sql"),
    )


def _read_text(path: Path) -> str:
    try:
        # "utf-8-sig" also accepts files saved with a BOM (e.g. by Windows Notepad).
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise CaseLoadError(f"Cannot read {path}: {exc}") from exc


def _is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _parse_case_json(text: str) -> dict:
    data = _load_json_object(text)

    missing = [key for key in REQUIRED_KEYS if key not in data]
    if missing:
        raise CaseLoadError(
            "case.json is missing required key(s): " + ", ".join(missing)
        )

    for key in _TEXT_KEYS:
        if not _is_non_empty_string(data[key]):
            raise CaseLoadError(f'case.json key "{key}" must be a non-empty string')

    _check_clues(data["clues"])
    return data


def _load_json_object(text: str) -> dict:
    """Parse the text as JSON and make sure the top level is an object."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise CaseLoadError(
            f"case.json is not valid JSON: {exc.msg} "
            f"(line {exc.lineno}, column {exc.colno})"
        ) from exc

    if not isinstance(data, dict):
        raise CaseLoadError("case.json must contain a JSON object at the top level")
    return data


def _check_clues(clues: object) -> None:
    """Check that clues is a non-empty list of {"title", "text"} objects."""
    if not isinstance(clues, list) or not clues:
        raise CaseLoadError('case.json key "clues" must be a non-empty list')

    for i, clue in enumerate(clues):
        if not isinstance(clue, dict):
            raise CaseLoadError(
                f'case.json clues[{i}] must be an object with "title" and "text"'
            )
        for key in _CLUE_KEYS:
            if not _is_non_empty_string(clue.get(key)):
                raise CaseLoadError(
                    f'case.json clues[{i}] key "{key}" must be a non-empty string'
                )
