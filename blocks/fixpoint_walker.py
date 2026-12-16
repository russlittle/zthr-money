from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, Generic, Hashable, TypeVar

S = TypeVar("S")


@dataclass(frozen=True)
class FixpointWalkResult:
    fixpoint_reached: bool
    abstract_states_visited: int
    transitions_explored: int
    dead_ends: list[str]
    invariant_violations: list[dict[str, Any]]

    @property
    def admits(self) -> bool:
        return self.fixpoint_reached and len(self.dead_ends) == 0 and len(self.invariant_violations) == 0


class GenericFixpointWalker(Generic[S]):
    """
    ZTHR Block 05: Generic Abstract-State Fixpoint Explorer (Section 7.5).
    Walks any application or workflow state machine via Breadth-First Search (BFS) over
    an abstract state projection function until no new abstract signatures are reachable.
    """

    def __init__(
        self,
        abstract_fn: Callable[[S], Hashable],
        actions_fn: Callable[[S], list[tuple[str, Callable[[S], S]]]],
        invariants: list[tuple[str, Callable[[S], bool]]],
        allow_terminal_fn: Callable[[S], bool] | None = None,
    ) -> None:
        self.abstract_fn = abstract_fn
        self.actions_fn = actions_fn
        self.invariants = invariants
        self.allow_terminal_fn = allow_terminal_fn or (lambda _: False)

    def walk(self, seeds: list[S], max_states: int = 500) -> FixpointWalkResult:
        visited: set[Hashable] = set()
        queue: deque[S] = deque()
        for s in seeds:
            sig = self.abstract_fn(s)
            if sig not in visited:
                visited.add(sig)
                queue.append(s)

        transitions = 0
        dead_ends: list[str] = []
        violations: list[dict[str, Any]] = []

        while queue and len(visited) <= max_states:
            state = queue.popleft()
            sig = self.abstract_fn(state)

            for inv_name, inv_check in self.invariants:
                if not inv_check(state):
                    violations.append({"state": str(sig), "invariant": inv_name})

            avail = self.actions_fn(state)
            if not avail and not self.allow_terminal_fn(state):
                dead_ends.append(str(sig))
                continue

            for action_name, step_fn in avail:
                next_state = step_fn(state)
                next_sig = self.abstract_fn(next_state)
                transitions += 1
                for inv_name, inv_check in self.invariants:
                    if not inv_check(next_state):
                        violations.append(
                            {
                                "from_state": str(sig),
                                "action": action_name,
                                "to_state": str(next_sig),
                                "invariant": inv_name,
                            }
                        )
                if next_sig not in visited:
                    visited.add(next_sig)
                    queue.append(next_state)

        return FixpointWalkResult(
            fixpoint_reached=(len(queue) == 0),
            abstract_states_visited=len(visited),
            transitions_explored=transitions,
            dead_ends=dead_ends,
            invariant_violations=violations,
        )
