"""Tests for sqlue.database (issue #4).

Most tests use the real Case 001 data. After every rejected write attempt the
tables are read again, to check that the data is unchanged and not only that
an error was shown.
"""

from pathlib import Path

import pytest

from sqlue.case_loader import CaseLoadError
from sqlue.database import (
    MSG_EMPTY,
    MSG_FUNCTION_BLOCKED,
    MSG_ONE_QUERY,
    MSG_SELECT_ONLY,
    SQL_ERROR_PREFIX,
    CaseDatabase,
    QueryError,
)

CASE_DIR = Path(__file__).resolve().parent.parent / "cases" / "case01"
CASE01_TABLES = ["students", "room_access_log", "club_membership", "cafe_purchases"]


def read_case_file(name):
    return (CASE_DIR / name).read_text(encoding="utf-8")


@pytest.fixture
def db():
    database = CaseDatabase(read_case_file("schema.sql"), read_case_file("data.sql"))
    yield database
    database.close()


def snapshot(database):
    """Every row of every table, to compare before and after an attack."""
    return {
        table: database.run_query(f"SELECT * FROM {table}").rows
        for table in database.get_schema()
    }


def error_message(database, sql):
    """Run a query that must fail, and return the message for the player."""
    with pytest.raises(QueryError) as exc_info:
        database.run_query(sql)
    return str(exc_info.value)


# Criterion 1: a valid SELECT returns the column names and all matching rows.
def test_select_returns_columns_and_rows(db):
    result = db.run_query("SELECT student_id, name FROM students WHERE student_id = 102")
    assert result.columns == ["student_id", "name"]
    assert result.rows == [(102, "Kim Seo-min")]


def test_select_with_no_matching_rows_still_returns_columns(db):
    result = db.run_query("SELECT name FROM students WHERE student_id = -1")
    assert result.columns == ["name"]
    assert result.rows == []


# Criterion 2: write statements are rejected and the data is unchanged.
@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO students VALUES (999, 'Hacker')",
        "UPDATE students SET name = 'Hacker'",
        "DELETE FROM students",
        "DROP TABLE students",
        "CREATE TABLE notes (text TEXT)",
        "WITH x AS (SELECT 1) DELETE FROM students",
    ],
)
def test_write_statements_are_rejected_and_data_is_unchanged(db, sql):
    before = snapshot(db)
    assert error_message(db, sql) == MSG_SELECT_ONLY
    assert snapshot(db) == before


# Criterion 3: two statements in one input are rejected and the data is unchanged.
@pytest.mark.parametrize(
    ("sql", "message"),
    [
        ("SELECT 1; DROP TABLE students", MSG_ONE_QUERY),
        ("SELECT name FROM students; DELETE FROM students", MSG_ONE_QUERY),
        # The first statement is already a write, so it is blocked as one.
        ("DROP TABLE students; SELECT 1", MSG_SELECT_ONLY),
    ],
)
def test_two_statements_are_rejected_and_data_is_unchanged(db, sql, message):
    before = snapshot(db)
    assert error_message(db, sql) == message
    assert snapshot(db) == before


# Criterion 4: PRAGMA and ATTACH are rejected.
@pytest.mark.parametrize(
    "sql",
    [
        "PRAGMA query_only = OFF",
        "PRAGMA table_info(students)",
        "SELECT * FROM pragma_table_info('students')",  # PRAGMA as a function
        "ATTACH DATABASE ':memory:' AS other",
    ],
)
def test_pragma_and_attach_are_rejected(db, sql):
    assert error_message(db, sql) == MSG_SELECT_ONLY


def test_protection_cannot_be_turned_off(db):
    before = snapshot(db)
    with pytest.raises(QueryError):
        db.run_query("PRAGMA query_only = OFF")
    assert error_message(db, "DELETE FROM students") == MSG_SELECT_ONLY
    assert snapshot(db) == before


# Criterion 5: lowercase, a trailing semicolon and WITH still run normally.
@pytest.mark.parametrize(
    "sql",
    [
        "select name from students where student_id = 102",
        "SELECT name FROM students WHERE student_id = 102;",
        "WITH s AS (SELECT * FROM students) SELECT name FROM s WHERE student_id = 102",
        "-- find one student\nSELECT name FROM students WHERE student_id = 102",
    ],
)
def test_normal_select_variants_run(db, sql):
    assert db.run_query(sql).rows == [("Kim Seo-min",)]


def test_with_recursive_is_allowed(db):
    sql = (
        "WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM n WHERE x < 3) "
        "SELECT x FROM n"
    )
    assert db.run_query(sql).rows == [(1,), (2,), (3,)]


# Criterion 6: errors return a readable message and do not crash.
@pytest.mark.parametrize("sql", ["", "   ", "-- only a comment"])
def test_empty_input_asks_for_a_query(db, sql):
    assert error_message(db, sql) == MSG_EMPTY


@pytest.mark.parametrize(
    ("sql", "detail"),
    [
        ("SELEC name FROM students", "syntax error"),
        ("SELECT * FROM nope", "no such table: nope"),
        ("SELECT nme FROM students", "no such column: nme"),
    ],
)
def test_sql_errors_keep_the_sqlite_detail(db, sql, detail):
    message = error_message(db, sql)
    assert message.startswith(SQL_ERROR_PREFIX)
    assert detail in message


def test_engine_still_works_after_an_error(db):
    with pytest.raises(QueryError):
        db.run_query("DROP TABLE students")
    assert db.run_query("SELECT COUNT(*) FROM students").rows == [(27,)]


# Criterion 7: no raw SQLite internals such as "not authorized".
@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM students",
        "PRAGMA query_only = OFF",
        "ATTACH ':memory:' AS x",
        "SELECT load_extension('x')",
    ],
)
def test_blocked_messages_hide_sqlite_internals(db, sql):
    assert "not authorized" not in error_message(db, sql)


def test_load_extension_is_blocked_with_a_readable_message(db):
    assert error_message(db, "SELECT load_extension('x')") == MSG_FUNCTION_BLOCKED


# Criterion 8: Case 001's solution.sql returns exactly one row.
def test_case01_solution_returns_exactly_one_row(db):
    assert len(db.run_query(read_case_file("solution.sql")).rows) == 1


# get_schema() for the schema viewer (#7).
def test_get_schema_lists_tables_in_schema_order(db):
    schema = db.get_schema()
    assert list(schema) == CASE01_TABLES
    assert schema["students"] == ["student_id", "name"]
    assert schema["room_access_log"] == ["student_id", "access_time"]


def test_get_schema_works_after_protection_is_on(db):
    with pytest.raises(QueryError):
        db.run_query("PRAGMA table_info(students)")
    assert list(db.get_schema()) == CASE01_TABLES


def test_get_schema_returns_a_copy(db):
    db.get_schema()["students"].append("changed")
    assert db.get_schema()["students"] == ["student_id", "name"]


# Broken case SQL is a loading error, reported like the case loader (#3).
@pytest.mark.parametrize(
    ("schema_sql", "data_sql", "detail"),
    [
        ("CREATE TABLE t (id INTEGER", "", "Could not create the case tables"),
        ("CREATE TABLE t (id INTEGER);", "INSERT INTO nope VALUES (1);", "Could not load the case data"),
    ],
)
def test_broken_case_sql_raises_case_load_error(schema_sql, data_sql, detail):
    with pytest.raises(CaseLoadError) as exc_info:
        CaseDatabase(schema_sql, data_sql)
    assert detail in str(exc_info.value)
