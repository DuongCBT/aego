"""Conflict Detection: flags contradictory Actions fired together for the
SAME event by the SAME graph (e.g. one path says ALLOW while another says
BLOCK). This is deliberately scoped to evaluation-result conflicts, not
exhaustive static contradiction analysis across every possible input
(a much harder SAT/SMT-style problem) or conflicts across different
policies — both are natural follow-ups, not attempted here."""

from dataclasses import dataclass

from domain.services.evaluation_engine import FiredAction
from domain.value_objects.builder import ActionKind

# 0 = permissive/passive (never conflicts with anything); higher = more
# restrictive. LOG is passive on purpose - logging is expected to co-occur
# with every other action, including ALLOW.
_RESTRICTIVENESS: dict[ActionKind, int] = {
    ActionKind.ALLOW: 0,
    ActionKind.LOG: 0,
    ActionKind.NOTIFY: 1,
    ActionKind.ENCRYPT: 2,
    ActionKind.REQUIRE_APPROVAL: 3,
    ActionKind.QUARANTINE: 4,
    ActionKind.BLOCK: 5,
}


@dataclass(slots=True, frozen=True)
class ActionConflict:
    action_a: FiredAction
    action_b: FiredAction
    reason: str


def detect_conflicts(fired_actions: list[FiredAction]) -> list[ActionConflict]:
    """A conflict is exactly: ALLOW fired alongside any restrictive action
    (restrictiveness >= 1) for the same event. Two different restrictive
    actions firing together (e.g. NOTIFY + BLOCK) is a normal combined
    response, not a conflict."""
    allow_actions = [a for a in fired_actions if a.action_kind == ActionKind.ALLOW]
    restrictive_actions = [a for a in fired_actions if _RESTRICTIVENESS[a.action_kind] >= 1]

    return [
        ActionConflict(
            action_a=allow,
            action_b=restrictive,
            reason=(
                f"'{allow.action_kind.value}' (node {allow.node_id}) contradicts "
                f"'{restrictive.action_kind.value}' (node {restrictive.node_id}) "
                "for the same event"
            ),
        )
        for allow in allow_actions
        for restrictive in restrictive_actions
    ]
