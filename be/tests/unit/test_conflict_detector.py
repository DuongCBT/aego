from domain.services.conflict_detector import detect_conflicts
from domain.services.evaluation_engine import FiredAction
from domain.value_objects.builder import ActionKind


def _fired(node_id, kind, priority=100):
    return FiredAction(node_id=node_id, action_kind=kind, priority=priority, configuration={})


def test_allow_and_block_conflict():
    conflicts = detect_conflicts([_fired("a1", ActionKind.ALLOW), _fired("a2", ActionKind.BLOCK)])
    assert len(conflicts) == 1
    assert conflicts[0].action_a.action_kind == ActionKind.ALLOW
    assert conflicts[0].action_b.action_kind == ActionKind.BLOCK


def test_allow_and_log_do_not_conflict():
    conflicts = detect_conflicts([_fired("a1", ActionKind.ALLOW), _fired("a2", ActionKind.LOG)])
    assert not conflicts


def test_two_restrictive_actions_do_not_conflict():
    conflicts = detect_conflicts([_fired("a1", ActionKind.NOTIFY), _fired("a2", ActionKind.BLOCK)])
    assert not conflicts


def test_no_actions_no_conflicts():
    assert detect_conflicts([]) == []


def test_allow_conflicts_with_every_restrictive_action_present():
    fired = [
        _fired("a1", ActionKind.ALLOW),
        _fired("a2", ActionKind.BLOCK),
        _fired("a3", ActionKind.QUARANTINE),
    ]
    conflicts = detect_conflicts(fired)
    assert len(conflicts) == 2
    kinds = {c.action_b.action_kind for c in conflicts}
    assert kinds == {ActionKind.BLOCK, ActionKind.QUARANTINE}
