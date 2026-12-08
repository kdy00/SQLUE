"""Data checks for Case 002 (issue #18).

Most tests load cases/case02/schema.sql and data.sql into an empty in-memory
SQLite database using only the standard library, so they do not depend on the
case loader (#3) or the SQL engine (#4).
test_solution_returns_the_stored_answer is the exception: it uses
load_case() and CaseDatabase, the same path the game uses (issue #19).

Why they exist: when someone edits the data later (for example adds a red
herring), it is easy to accidentally create a second correct answer. These
checks catch that on every run.
"""

import sqlite3
from pathlib import Path

import pytest

from sqlue.case_loader import load_case
from sqlue.database import CaseDatabase

CASE_DIR = Path(__file__).resolve().parent.parent / "cases" / "case02"

# Number of fictional students (Case 002 design, issue #16).
EXPECTED_STUDENT_COUNT = 27

# Decision 2 in #16: a booth is closed when MORE than 5 students joined.
CLOSING_THRESHOLD = 5

# Highest height among height-prize participants. It must be exactly 182:
# solution.sql ("taller than 182") and the clue text use this value.
# The wallet owner must be taller than this, so condition (2) is implied
# by condition (1) (Decision 7).
MAX_HEIGHT_PRIZE_HEIGHT = 182

# Red herrings: each one meets some, but not all, of the four conditions.
# They are listed by student_id so renaming a student does not break the test.
RED_HERRING_IDS = {
    104: "height 182 (boundary), violates only condition (1)",
    112: "height 162, violates only condition (1)",
    127: "joined the closed 'goods' booth, violates only condition (3)",
    110: "3rd prize instead of 5th, violates only condition (4)",
    106: "skipped the lottery, violates only condition (4)",
}


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript((CASE_DIR / "schema.sql").read_text(encoding="utf-8"))
    conn.executescript((CASE_DIR / "data.sql").read_text(encoding="utf-8"))
    yield conn
    conn.close()

@pytest.mark.parametrize("table", ["booth_participants", "lottery_results"])
def test_every_student_id_refers_to_existing_student(db, table):
    (row_count,) = db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
    assert row_count > 0, f"{table} is empty, so this check would always pass"

    orphans = db.execute(
        f"""
        SELECT t.student_id
        FROM {table} t
        LEFT JOIN students s ON t.student_id = s.student_id
        WHERE s.student_id IS NULL
        """
    ).fetchall()
    assert orphans == [], (
        f"{table} refers to student_id values that are not in students: "
        f"{sorted(row[0] for row in orphans)}"
    )


def run_solution(db):
    solution = (CASE_DIR / "solution.sql").read_text(encoding="utf-8")
    return db.execute(solution).fetchall()


def test_case02_has_expected_number_of_students(db):
    (count,) = db.execute("SELECT COUNT(*) FROM students").fetchone()
    assert count == EXPECTED_STUDENT_COUNT, (
        f"expected {EXPECTED_STUDENT_COUNT} students, found {count}"
    )


def test_solution_returns_exactly_one_row(db):
    rows = run_solution(db)
    assert len(rows) == 1, (
        f"solution.sql must return exactly one row (the wallet owner), "
        f"got {len(rows)}: {rows}"
    )


def test_exactly_one_booth_is_closed(db):
    closed = db.execute(
        "SELECT booth, COUNT(*) FROM booth_participants "
        "GROUP BY booth HAVING COUNT(*) > ?",
        (CLOSING_THRESHOLD,),
    ).fetchall()
    assert len(closed) == 1, (
        f"exactly one booth must have more than {CLOSING_THRESHOLD} "
        f"participants, found {len(closed)}: {closed}"
    )


def test_tallest_height_prize_participant_is_182_cm(db):
    (tallest,) = db.execute(
        "SELECT MAX(s.height) FROM students s "
        "JOIN booth_participants b ON b.student_id = s.student_id "
        "WHERE b.booth = 'height_prize'"
    ).fetchone()
    assert tallest == MAX_HEIGHT_PRIZE_HEIGHT, (
        f"the tallest height_prize participant must be "
        f"{MAX_HEIGHT_PRIZE_HEIGHT} cm, found {tallest}"
    )


def test_red_herrings_are_not_in_the_answer(db):
    answer_names = {row[0] for row in run_solution(db)}
    for student_id, reason in RED_HERRING_IDS.items():
        row = db.execute(
            "SELECT name FROM students WHERE student_id = ?", (student_id,)
        ).fetchone()
        assert row is not None, f"red herring {student_id} is not in students"
        assert row[0] not in answer_names, (
            f"red herring {student_id} {row[0]} ({reason}) appears in the answer"
        )


def test_lottery_results_match_lottery_booth(db):
    in_results = {r[0] for r in db.execute("SELECT student_id FROM lottery_results")}
    in_booth = {
        r[0]
        for r in db.execute(
            "SELECT student_id FROM booth_participants WHERE booth = 'lottery'"
        )
    }
    assert in_results == in_booth, (
        f"lottery_results and the 'lottery' booth must have the same students. "
        f"Only in lottery_results: {sorted(in_results - in_booth)}. "
        f"Only in the lottery booth: {sorted(in_booth - in_results)}."
    )


def test_solution_returns_the_stored_answer():
    """solution.sql on the real data returns one row: the name stored in case.json."""
    case = load_case(CASE_DIR)
    game_db = CaseDatabase(case.schema_sql, case.data_sql)
    try:
        result = game_db.run_query(case.solution_sql)
    finally:
        game_db.close()

    assert len(result.rows) == 1, f"expected exactly one row, got {len(result.rows)}"
    assert "name" in result.columns, f"no 'name' column in {result.columns}"
    name = result.rows[0][result.columns.index("name")]
    assert name == case.answer  # exact match: no strip(), no lower()
