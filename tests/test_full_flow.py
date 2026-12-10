"""Full flow check: case 001 -> case 002 in the real game order (issue #27).

Each case already has its own data test. This file checks the combined path
the game uses (CaseProgress -> CaseDatabase -> check_answer): the case order,
each solution.sql matching its answer, an earlier answer being judged wrong
on a later case, and case 002's database not containing case 001's tables.
Closing the old database after "Next case" is covered by
tests/test_case_progress.py::test_old_database_is_closed_after_advance.
"""

import pytest

from sqlue.case_progress import DEFAULT_CASE_ORDER, CaseProgress
from sqlue.database import QueryError
from sqlue.game import check_answer


@pytest.fixture
def progress():
    p = CaseProgress()
    yield p
    p.close()


def run_solution(progress):
    """Run the current case's solution.sql on the current database."""
    case = progress.current_case
    result = progress.database.run_query(case.solution_sql)
    assert len(result.rows) == 1, (
        f"{progress.current_case_id}: expected exactly one row, got {len(result.rows)}"
    )
    return result.rows[0][result.columns.index("name")]


def test_every_case_is_solved_in_game_order(progress):
    solved = []
    for case_id in DEFAULT_CASE_ORDER:
        assert progress.current_case_id == case_id
        answer = progress.current_case.answer

        assert run_solution(progress) == answer  # exact match, like the game
        for earlier in solved:
            assert not check_answer(earlier, answer), (
                f"{case_id}: an earlier case's answer ({earlier}) is judged correct"
            )
        solved.append(answer)

        if progress.has_next():
            progress.advance()

    assert progress.advance() is None  # no case after the last one


def test_case02_database_has_no_case01_tables(progress):
    progress.advance()
    with pytest.raises(QueryError):
        progress.database.run_query("SELECT * FROM cafe_purchases")
