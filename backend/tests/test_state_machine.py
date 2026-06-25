"""Unit tests for the assignment state machine (docs/03 §4)."""
from __future__ import annotations

import pytest

from app.services.assignments import (
    DISRUPTION_TRANSITIONS,
    IllegalTransition,
    can_transition,
    transition,
)


def test_happy_path_lifecycle():
    state = "proposed"
    for nxt in ["notified", "accepted", "en_route", "on_site", "completed"]:
        state = transition(state, nxt)
    assert state == "completed"


def test_illegal_transition_raises():
    with pytest.raises(IllegalTransition):
        transition("proposed", "completed")


def test_decline_is_legal_from_notified():
    assert can_transition("notified", "declined")
    assert transition("notified", "declined") == "declined"


def test_completed_is_terminal():
    assert not can_transition("completed", "en_route")


def test_decline_and_no_ack_emit_disruption():
    assert DISRUPTION_TRANSITIONS == {"declined", "no_ack"}
