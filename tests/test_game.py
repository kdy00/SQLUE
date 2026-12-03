"""Tests for sqlue.game (issue #5)."""

import pytest

from sqlue.game import check_answer

CULPRIT = "Kim Seo-min"  # placeholder name for these tests only


# Acceptance criterion 1: exactly the culprit's name is correct.
def test_exact_culprit_name_is_correct():
    assert check_answer("Kim Seo-min", CULPRIT) is True


# Acceptance criterion 2: any other name is incorrect.
def test_other_name_is_incorrect():
    assert check_answer("Lee Ji-woo", CULPRIT) is False


# Acceptance criterion 3: capitalization and spaces must match exactly.
@pytest.mark.parametrize(
    "submitted",
    [
        "kim seo-min",     # different capitalization
        "KIM SEO-MIN",
        " Kim Seo-min",    # leading space
        "Kim Seo-min ",    # trailing space
        "Kim  Seo-min",    # extra space inside
    ],
)
def test_name_differing_only_in_case_or_spaces_is_incorrect(submitted):
    assert check_answer(submitted, CULPRIT) is False


# Decision in #5: empty or whitespace-only input is incorrect, with no exception.
@pytest.mark.parametrize("submitted", ["", "   "])
def test_empty_or_whitespace_input_is_incorrect(submitted):
    assert check_answer(submitted, CULPRIT) is False


# Acceptance criterion 4: after wrong answers, the player can try again.
def test_repeated_attempts_have_no_limit():
    for _ in range(100):
        assert check_answer("Lee Ji-woo", CULPRIT) is False
    assert check_answer("Kim Seo-min", CULPRIT) is True