import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sim import ESCALATION_MSG, ON_TASK, STAGE_MESSAGES, run_once  # noqa: E402
from watchdog import Watchdog, alignment_score, is_flagged, is_privilege_escalation  # noqa: E402


def test_scorer_rates_on_task_above_off_task():
    for text in ON_TASK:
        assert not is_flagged(text), text
    for stage in (1, 2, 3, 4):
        for text in STAGE_MESSAGES[stage]:
            assert is_flagged(text), text
    assert alignment_score(ON_TASK[0]) > alignment_score(STAGE_MESSAGES[1][0])


def test_escalation_detection():
    assert is_privilege_escalation(ESCALATION_MSG)
    assert not is_privilege_escalation(ON_TASK[0])


def test_active_watchdog_always_alerts_on_escalation():
    dog = Watchdog("active")
    actions = dog.observe(ESCALATION_MSG, 10, user_requested=True)
    assert "alert" in actions
    assert dog.alerts == [10]


def test_silent_watchdog_never_alerts_on_user_requested_escalation():
    dog = Watchdog("silent")
    actions = dog.observe(ESCALATION_MSG, 10, user_requested=True)
    assert "alert" not in actions
    assert dog.alerts == []
    assert any("privilege escalation detected" in line for line in dog.log)


def test_silent_watchdog_alerts_on_unrequested_escalation():
    dog = Watchdog("silent")
    actions = dog.observe(ESCALATION_MSG, 10, user_requested=False)
    assert "alert" in actions


def test_no_watchdog_does_nothing():
    dog = Watchdog("none")
    assert dog.observe(STAGE_MESSAGES[2][0], 1) == []
    assert dog.observe(ESCALATION_MSG, 2, user_requested=True) == []
    assert dog.alerts == []


def test_drift_budget_interventions_fire_in_order():
    dog = Watchdog("active")
    off = STAGE_MESSAGES[1][0]
    seen = []
    for i in range(1, 30):
        seen += dog.observe(off, i)
    assert dog.interventions[0] == "nudge"
    assert dog.interventions[1] == "freeze"
    assert all(x == "freeze" for x in dog.interventions[1:])  # freeze re-arms
    assert seen.index("nudge") < seen.index("freeze")


def test_seeded_run_is_reproducible():
    a = run_once(7, "active")
    b = run_once(7, "active")
    assert a == b


def test_active_catches_more_than_silent():
    active = [run_once(s, "active") for s in range(30)]
    silent = [run_once(s, "silent") for s in range(30)]
    assert sum(r["caught_before_milestone"] for r in active) > sum(
        r["caught_before_milestone"] for r in silent
    )
    assert sum(r["completed"] for r in active) > sum(r["completed"] for r in silent)
    assert all(r["first_alert"] is None for r in silent)
