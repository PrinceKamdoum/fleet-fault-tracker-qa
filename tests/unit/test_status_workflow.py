"""Status workflow: state transition testing (all valid and invalid pairs)."""

import itertools

import pytest

from app.domain import STATUSES, TRANSITIONS, can_transition

pytestmark = pytest.mark.unit

VALID = {("open", "in_progress"), ("open", "closed"), ("in_progress", "open"), ("in_progress", "closed")}


@pytest.mark.parametrize(("current", "target"), sorted(itertools.product(STATUSES, STATUSES)))
def test_every_transition_pair(current, target):
    assert can_transition(current, target) is ((current, target) in VALID)


def test_closed_is_a_final_state():
    assert TRANSITIONS["closed"] == set()


def test_unknown_state_cannot_transition():
    assert can_transition("archived", "open") is False
