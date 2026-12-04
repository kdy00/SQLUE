# SQLUE design notes

This document records the architecture, module interfaces, and important decisions of SQLUE. Each section links to the issue where the decision was made.

## Continuous integration (#8)

The workflow `.github/workflows/ci.yml` runs `python -m pytest` with GitHub Actions on every pull request into `main` and on every push to `main`.

**What CI checks**

- The Case 001 data (`tests/test_case01_data.py`): the case has 27 students, every `student_id` in `room_access_log`, `club_membership` and `cafe_purchases` refers to an existing student, and `solution.sql` returns exactly one row.
- The game logic tests added in #3 (case loader), #4 (SQL engine) and #5 (answer checking), once they are merged.

**What CI does not check**

- The Tkinter screens. The CI machine has no display, so the tests must not import the UI package (`sqlue/ui/`). The screens are checked by hand using `docs/manual-checks.md`.

**Decisions**

- Python versions: CI tests **3.13**, the lowest supported version and the one the team uses, and **3.15**, the latest release, so that the README's "Python 3.13 or later" is checked at both ends.
- Merging: both checks (`test (3.13)` and `test (3.15)`) are required in the `main` branch protection settings, so a pull request cannot be merged while they fail.
- Dependencies: pytest is the only development dependency and is listed in `requirements-dev.txt`. CI and `CONTRIBUTING.md` use the same install command.
- The workflow only reads the repository (`permissions: contents: read`) and needs no secrets or tokens.

## SQL engine (#4)

`sqlue/database.py` creates an in-memory SQLite database for one case and runs the player's queries. The interface was proposed in a comment on #4 and agreed with the team.

```python
db = CaseDatabase(case.schema_sql, case.data_sql)
result = db.run_query("SELECT name FROM students")  # result.columns, result.rows
db.get_schema()  # {"students": ["student_id", "name"], ...}
```

**Approach**

1. Run `schema.sql` and `data.sql`. They contain `CREATE` and `INSERT` by design, so this happens before any protection.
2. Read the table and column names for `get_schema()`.
3. Switch on the protection. SQLite's authorizer (`set_authorizer`) allows only reading actions: `SELECT`, reading a column, calling a function, and `WITH RECURSIVE`. Every other action (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `PRAGMA`, `ATTACH`, ...) is denied before it runs. `PRAGMA query_only = ON` is also set as a second layer.

**Why not the simpler options**

- `PRAGMA query_only = ON` alone: a player could run `PRAGMA query_only = OFF`. With the authorizer, every `PRAGMA` is denied, so the setting cannot be changed.
- Checking that the text starts with `SELECT`: comments, `WITH`, and a second statement after `;` make this easy to get wrong. The authorizer checks what SQLite will actually do, not the text.

**Errors**

- `run_query` raises `QueryError`. `str(error)` can be shown to the player as it is:
  - empty input or only a comment: "Please type a SQL query."
  - a denied action: "Only SELECT queries are allowed."
  - `load_extension()`: "This function is not allowed." Python keeps extension loading off, so the call would fail anyway, but SQLite's own message for it is "not authorized". The authorizer denies this function by name, which also keeps it blocked if extension loading were ever turned on.
  - two statements in one input: "Please run one query at a time."
  - a syntax error, unknown table or unknown column: "SQL error: " followed by SQLite's own message (for example "SQL error: no such column: nme"), because it tells the player what to fix.
- If `schema.sql` or `data.sql` fails to run, `CaseDatabase` raises `CaseLoadError` from #3, so the screens handle every loading problem the same way (agreed with the owner of #3).

**Schema viewer (#7)**

`PRAGMA` is denied after step 3, so the table and column names are read in step 2 and returned by `get_schema()`. Tables are listed in the order they are created in `schema.sql`. This was agreed with the owner of #7.

**Known limitations**

- There is no time limit. A very expensive query, or a `WITH RECURSIVE` query that never stops, freezes the game. `WITH RECURSIVE` is still allowed because it is normal SQL, and limiting the running time is outside #4.
- `SELECT 1;;` (two semicolons) counts as two statements and is rejected.
- Python's `sqlite3` has no separate error type for "more than one statement", so the engine recognises it by its message text. CI runs the tests on 3.13 and 3.15, so a change in a new Python version is noticed.
- The player can read `sqlite_master` with `SELECT`. This only shows the table definitions, which the schema viewer shows anyway.
- Call `close()` when the database is no longer needed. Python 3.13 and later warn about unclosed connections.
