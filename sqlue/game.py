"""Answer checking for the accusation (issue #5).

This module only decides whether a submitted name is the culprit.
It does not read case files (#3), run SQL (#4), or know about the UI (#6).
It must not import Tkinter.
"""


def check_answer(submitted: str, correct: str) -> bool:
    """Return True only if `submitted` is exactly the same as `correct`.

    The comparison is exact: no trimming and no case change. Normalizing the
    input (for example, detecting empty input) belongs to the UI layer (#6).
    An empty or whitespace-only string is simply incorrect; no exception is raised.
    """
    return submitted == correct