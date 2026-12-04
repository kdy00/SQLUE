"""SQL engine: one in-memory database per case, read-only for the player (issue #4).

This module creates the case database from SQL text and runs the player's
queries. It does not read case files (#3), check answers (#5), or know
anything about the UI (#6, #7). It must not import Tkinter.

Order inside CaseDatabase:
    1. run schema.sql and data.sql (they contain CREATE and INSERT by design)
    2. read the table and column names for get_schema()
    3. switch on the read-only protection
"""

import sqlite3
from dataclasses import dataclass

from sqlue.case_loader import CaseLoadError

# Messages shown to the player as they are (str(error)).
MSG_EMPTY = "Please type a SQL query."
MSG_SELECT_ONLY = "Only SELECT queries are allowed."
MSG_ONE_QUERY = "Please run one query at a time."
MSG_FUNCTION_BLOCKED = "This function is not allowed."
SQL_ERROR_PREFIX = "SQL error: "

# The only actions the authorizer allows once the protection is on.
# Everything else (INSERT, DROP, PRAGMA, ATTACH, ...) is denied.
_ALLOWED_ACTIONS = frozenset(
    {
        sqlite3.SQLITE_SELECT,  # a SELECT statement
        sqlite3.SQLITE_READ,  # reading a column of a table
        sqlite3.SQLITE_FUNCTION,  # calling a function such as COUNT or UPPER
        sqlite3.SQLITE_RECURSIVE,  # WITH RECURSIVE (allowed, see docs/design.md)
    }
)

# Functions denied even though function calls are allowed. Python already keeps
# extension loading off; denying it here also keeps SQLite's raw
# "not authorized" message from reaching the player.
_BLOCKED_FUNCTIONS = frozenset({"load_extension"})

class QueryError(Exception):
    """Raised when a player query is blocked or fails.

    str(error) is a message that can be shown to the player as it is.
    """


@dataclass(frozen=True)
class QueryResult:
    """The result of one query: column names and rows (a list of tuples)."""

    columns: list[str]
    rows: list[tuple]


class CaseDatabase:
    """An in-memory SQLite database for one case."""

    def __init__(self, schema_sql: str, data_sql: str) -> None:
        self._conn = sqlite3.connect(":memory:")
        self._run_case_script(schema_sql, "Could not create the case tables")
        self._run_case_script(data_sql, "Could not load the case data")

        # Read the schema now: PRAGMA is blocked once the protection is on.
        self._schema = self._read_schema()

        # Protection: the authorizer is the real guard. query_only is a second
        # layer; the player cannot switch it off because PRAGMA is denied.
        self._conn.execute("PRAGMA query_only = ON")
        self._blocked_message = None
        self._conn.set_authorizer(self._authorize)

    def run_query(self, sql: str) -> QueryResult:
        """Run one player query and return its columns and rows.

        Raises QueryError with a readable message if the query is blocked
        or fails.
        """
        self._blocked_message = None
        try:
            cursor = self._conn.execute(sql)
            rows = cursor.fetchall()
        except sqlite3.Error as exc:
            raise QueryError(self._message_for(exc)) from exc

        # Empty input or only a comment: SQLite runs nothing and gives no columns.
        if cursor.description is None:
            raise QueryError(MSG_EMPTY)

        columns = [d[0] for d in cursor.description]
        return QueryResult(columns=columns, rows=rows)

    def get_schema(self) -> dict[str, list[str]]:
        """Return {table name: [column names]}, in the order of schema.sql."""
        # Copy, so a caller cannot change the stored schema.
        return {table: list(columns) for table, columns in self._schema.items()}

    def close(self) -> None:
        """Close the database. Python 3.13+ warns about unclosed connections."""
        self._conn.close()

    # --- internal helpers -------------------------------------------------

    def _run_case_script(self, script: str, what: str) -> None:
        try:
            self._conn.executescript(script)
        except sqlite3.Error as exc:
            self._conn.close()
            raise CaseLoadError(f"{what}: {exc}") from exc

    def _read_schema(self) -> dict[str, list[str]]:
        # rowid order of sqlite_master is the order the tables were created.
        tables = [
            row[0]
            for row in self._conn.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid"
            )
        ]
        return {
            table: [
                row[0]
                for row in self._conn.execute(
                    "SELECT name FROM pragma_table_info(?) ORDER BY cid", (table,)
                )
            ]
            for table in tables
        }

    def _authorize(self, action, arg1, arg2, db_name, trigger) -> int:
        # For SQLITE_FUNCTION, arg2 is the function name.
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or "").lower() in _BLOCKED_FUNCTIONS:
            self._blocked_message = MSG_FUNCTION_BLOCKED
            return sqlite3.SQLITE_DENY
        if action in _ALLOWED_ACTIONS:
            return sqlite3.SQLITE_OK
        self._blocked_message = MSG_SELECT_ONLY
        return sqlite3.SQLITE_DENY

    def _message_for(self, exc: sqlite3.Error) -> str:
        if self._blocked_message:
            # SQLite itself only says "not authorized", which is not readable.
            return self._blocked_message
        # sqlite3 has no separate error type for "more than one statement",
        # so the message is checked. The tests run on 3.13 and 3.15 in CI,
        # so a change of this message in a new Python version is noticed.
        if "one statement at a time" in str(exc):
            return MSG_ONE_QUERY
        return SQL_ERROR_PREFIX + str(exc)
