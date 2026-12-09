import json

import pytest

from sqlue.case_loader import CaseLoadError
from sqlue.case_progress import CaseProgress
from sqlue.database import QueryError


def make_case(cases_dir, name, title, student_names):
    """Create a minimal valid case folder (all files the loader requires)."""
    folder = cases_dir / name
    folder.mkdir(parents=True)
    (folder / "schema.sql").write_text(
        "CREATE TABLE students (student_id INTEGER, name TEXT);"
    )
    rows = ", ".join(f"({i}, '{n}')" for i, n in enumerate(student_names, 1))
    (folder / "data.sql").write_text(f"INSERT INTO students VALUES {rows};")
    (folder / "solution.sql").write_text("SELECT name FROM students LIMIT 1;")
    (folder / "case.json").write_text(
        json.dumps(
            {
                "title": title,
                "story": f"{title} story",
                "clues": [{"title": f"{title} clue", "text": f"{title} clue text"}],
                "answer": student_names[0],
            }
        )
    )


@pytest.fixture
def cases_dir(tmp_path):
    make_case(tmp_path, "caseA", "Case A", ["Kim", "Lee"])
    make_case(tmp_path, "caseB", "Case B", ["Park", "Choi", "Jung"])
    return tmp_path


@pytest.fixture
def make_progress(cases_dir):
    """Build CaseProgress objects and close them after the test."""
    created = []

    def _make(order):
        progress = CaseProgress(cases_dir, case_order=order)
        created.append(progress)
        return progress

    yield _make
    for progress in created:
        progress.close()


@pytest.fixture
def progress(make_progress):
    return make_progress(["caseA", "caseB"])


def test_starts_at_first_case(progress):
    assert progress.current_case_id == "caseA"
    assert progress.current_case.title == "Case A"
    assert progress.has_next() is True


def test_advance_loads_second_case(progress):
    case = progress.advance()
    assert progress.current_case_id == "caseB"
    assert case.title == "Case B"
    assert progress.current_case.story == "Case B story"
    assert progress.current_case.clues[0].title == "Case B clue"
    assert progress.current_case.clues[0].text == "Case B clue text"


def test_no_next_case_after_last(progress):
    progress.advance()
    assert progress.has_next() is False
    assert progress.advance() is None  # no exception
    assert progress.current_case_id == "caseB"  # stays on the last case


def test_database_switches_after_advance(progress):
    rows_before = progress.database.run_query("SELECT name FROM students").rows
    progress.advance()
    rows_after = progress.database.run_query("SELECT name FROM students").rows
    assert rows_before == [("Kim",), ("Lee",)]
    assert rows_after == [("Park",), ("Choi",), ("Jung",)]


def test_old_database_is_closed_after_advance(progress):
    old_db = progress.database
    progress.advance()
    with pytest.raises(QueryError):  # a closed connection cannot run queries
        old_db.run_query("SELECT 1")


def test_missing_case_error_names_the_case(make_progress):
    progress = make_progress(["caseA", "caseZ"])
    with pytest.raises(CaseLoadError, match="caseZ"):
        progress.advance()


def test_failed_advance_keeps_current_case(make_progress):
    progress = make_progress(["caseA", "caseZ"])
    with pytest.raises(CaseLoadError):
        progress.advance()
    assert progress.current_case_id == "caseA"
    rows = progress.database.run_query("SELECT name FROM students").rows
    assert rows == [("Kim",), ("Lee",)]


def test_default_order_starts_at_case01():
    # Uses the real cases/ folder (issues #2, #3). Case 002 is not needed here.
    progress = CaseProgress()
    try:
        assert progress.current_case_id == "case01"
    finally:
        progress.close()


def test_real_cases_advance_from_case01_to_case02():
    progress = CaseProgress()
    try:
        before = progress.database.run_query("SELECT * FROM students").rows
        case = progress.advance()
        after = progress.database.run_query("SELECT * FROM students").rows

        assert progress.current_case_id == "case02"
        assert case.title and case.story and case.clues
        assert before != after  # the database really switched
        assert progress.has_next() is False
    finally:
        progress.close()

def test_missing_case_folder_error_names_the_case(make_progress):
    progress = make_progress(["caseA", "caseZ"])
    with pytest.raises(CaseLoadError, match="Case 'caseZ' could not be loaded"):
        progress.advance()


def test_missing_case_file_error_names_the_case(cases_dir, make_progress):
    (cases_dir / "caseB" / "case.json").unlink()  # delete one required file
    progress = make_progress(["caseA", "caseB"])
    with pytest.raises(CaseLoadError, match="Case 'caseB' could not be loaded"):
        progress.advance()
