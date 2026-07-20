"""Simulator: runs the Evaluation Engine over one or more sample Events and
packages the results (including Conflict Detection) into a report. This is
a dry run — nothing is persisted and no real traffic is touched, unlike
fe/'s existing 'Simulate Outbound Flow' button, which is a purely cosmetic
client-side animation (see the earlier codebase analysis). This is the real
structural/logical evaluation that button should eventually call."""

from dataclasses import dataclass, field

from domain.entities.builder import BuilderGraph
from domain.repositories.dictionary_provider import DictionaryProvider
from domain.services.conflict_detector import ActionConflict, detect_conflicts
from domain.services.evaluation_engine import Event, FiredAction, evaluate
from domain.services.execution_graph_compiler import ExecutionGraph


@dataclass(slots=True, frozen=True)
class SimulationEventResult:
    event: Event
    node_results: dict[str, bool]
    fired_actions: list[FiredAction]
    conflicts: list[ActionConflict]


@dataclass(slots=True, frozen=True)
class SimulationReport:
    policy_version_id: str
    results: list[SimulationEventResult] = field(default_factory=list)

    @property
    def total_events(self) -> int:
        return len(self.results)

    @property
    def events_with_conflicts(self) -> int:
        return sum(1 for r in self.results if r.conflicts)


async def simulate(
    graph: BuilderGraph,
    execution_graph: ExecutionGraph,
    events: list[Event],
    dictionary_provider: DictionaryProvider,
) -> SimulationReport:
    results: list[SimulationEventResult] = []
    for event in events:
        outcome = await evaluate(graph, execution_graph, event, dictionary_provider)
        conflicts = detect_conflicts(outcome.fired_actions)
        results.append(
            SimulationEventResult(
                event=event,
                node_results=outcome.node_results,
                fired_actions=outcome.fired_actions,
                conflicts=conflicts,
            )
        )
    return SimulationReport(policy_version_id=graph.policy_version_id, results=results)
