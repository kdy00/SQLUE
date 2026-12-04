"""Tests for sqlue.case_loader (issue #3).

Each test builds a small case folder in a temporary directory, so these tests
do not depend on the real cases/ data (except the last one) or on Tkinter.
"""

import json
from pathlib import Path

import pytest

from sqlue.case_loader import REQUIRED_FILES, REQUIRED_KEYS, CaseLoadError, Clue, load_case

CASE_DIR = Path(__file__).resolve().parent.parent / "cases" / "case01"

VALID_META = {
    "title": "Test Case",
    "story": "Something happened.",
    "clues": [
        {"title": "Witness statement", "text": "I saw someone leave."},
        {"title": "Lab analysis", "text": "The drink was green."},
    ],
    "answer": "Test Culprit",
}
SQL_FILES = {
    "schema.sql": "CREATE TABLE t (id INTEGER);",
    "data.sql": "INSERT INTO t VALUES (1);",
    "solution.sql": "SELECT id FROM t;",
}


def write_case(folder, meta=VALID_META, skip=()):
    """Create a case folder, leaving out the files named in `skip`."""
    folder.mkdir(parents=True, exist_ok=True)
    if "case.json" not in skip:
        (folder / "case.json").write_text(json.dumps(meta), encoding="utf-8")
    for name, content in SQL_FILES.items():
        if name not in skip:
            (folder / name).write_text(content, encoding="utf-8")


def load_error_message(folder):
    """Load a case that must fail, and return the error message."""
    with pytest.raises(CaseLoadError) as exc_info:
        load_case(folder)
    return str(exc_info.value)


# Acceptance criterion 1: a valid folder gives a Case with the file contents.
def test_valid_case_returns_all_file_contents(tmp_path):
    write_case(tmp_path)
    case = load_case(tmp_path)
    assert case.title == "Test Case"
    assert case.story == "Something happened."
    assert case.clues == (
        Clue("Witness statement", "I saw someone leave."),
        Clue("Lab analysis", "The drink was green."),
    )
    assert case.answer == "Test Culprit"
    assert case.schema_sql == SQL_FILES["schema.sql"]
    assert case.data_sql == SQL_FILES["data.sql"]
    assert case.solution_sql == SQL_FILES["solution.sql"]


# Acceptance criterion 2: a missing folder is reported by name.
def test_missing_folder_error_names_the_folder(tmp_path):
    folder = tmp_path / "no_such_case"
    assert str(folder) in load_error_message(folder)


# Acceptance criterion 3: a missing required file is reported by name.
@pytest.mark.parametrize("name", REQUIRED_FILES)
def test_missing_required_file_is_named(tmp_path, name):
    write_case(tmp_path, skip=(name,))
    assert name in load_error_message(tmp_path)


def test_all_missing_files_are_listed_together(tmp_path):
    write_case(tmp_path, skip=("schema.sql", "solution.sql"))
    message = load_error_message(tmp_path)
    assert "schema.sql" in message
    assert "solution.sql" in message
    assert "data.sql" not in message


# Acceptance criterion 4: a bad case.json says what is wrong.
def test_invalid_json_syntax_is_reported(tmp_path):
    write_case(tmp_path)
    (tmp_path / "case.json").write_text("{ not json", encoding="utf-8")
    assert "not valid JSON" in load_error_message(tmp_path)


@pytest.mark.parametrize("key", REQUIRED_KEYS)
def test_missing_required_key_is_named(tmp_path, key):
    meta = {k: v for k, v in VALID_META.items() if k != key}
    write_case(tmp_path, meta=meta)
    assert key in load_error_message(tmp_path)


@pytest.mark.parametrize("key", ["title", "story", "answer"])
@pytest.mark.parametrize("bad_value", ["", "   ", 123])
def test_title_and_story_and_answer_must_be_non_empty_text(tmp_path, key, bad_value):
    write_case(tmp_path, meta={**VALID_META, key: bad_value})
    assert key in load_error_message(tmp_path)


@pytest.mark.parametrize(
    "bad_clues",
    [
        [],  # no clues at all
        "a clue",  # not a list
        ["just text"],  # item is not an object
        [{"title": "No text key"}],  # item is missing "text"
        [{"title": "", "text": "Empty title"}],  # item has an empty title
    ],
)
def test_malformed_clues_are_rejected(tmp_path, bad_clues):
    write_case(tmp_path, meta={**VALID_META, "clues": bad_clues})
    assert "clues" in load_error_message(tmp_path)


# The answer must reach #5 exactly as written: no trimming, no case change.
def test_answer_is_returned_exactly_as_written(tmp_path):
    write_case(tmp_path, meta={**VALID_META, "answer": " Im Hui-jae "})
    assert load_case(tmp_path).answer == " Im Hui-jae "


# Windows Notepad can save UTF-8 files with a BOM; they must still load.
def test_case_json_saved_with_bom_is_readable(tmp_path):
    write_case(tmp_path)
    raw = (tmp_path / "case.json").read_bytes()
    (tmp_path / "case.json").write_bytes(b"\xef\xbb\xbf" + raw)
    assert load_case(tmp_path).title == "Test Case"


# The real Case 001 folder must load with the values agreed in #2 and #5.
def test_real_case01_loads_with_three_clues():
    case = load_case(CASE_DIR)
    assert len(case.clues) == 3
    assert case.title == "The Lab Laptop Incident"
    assert case.story.strip()
    assert case.answer == "Im Hui-jae"
    assert case.schema_sql == (CASE_DIR / "schema.sql").read_text(encoding="utf-8-sig")
    assert case.data_sql == (CASE_DIR / "data.sql").read_text(encoding="utf-8-sig")
    assert case.solution_sql == (CASE_DIR / "solution.sql").read_text(encoding="utf-8-sig")
