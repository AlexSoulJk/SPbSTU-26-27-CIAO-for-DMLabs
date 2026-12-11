
from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ControllerAutomaton,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import SelectInput, SelectResult


@dataclass
class SelectorContext(AutomatonContext):
    p: int = 0
    L: list[int] = field(default_factory=list)
    D: list[int] = field(default_factory=list)

    u: int = 0
    best: int = 0
    v: int = 1

    tick_count: int = 0


class Selector(ControllerAutomaton[SelectorContext]):

    # States

    idle = State(initial=True)
    head = State()
    check = State()

    # Input commands

    @provided_command
    def select(self, request: SelectInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    # Output commands

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def ret_select(self, result: SelectResult) -> None: ...

    # Guards

    @guard
    def has_vertex(self, ctx: SelectorContext) -> bool:
        return ctx.v <= ctx.p

    @guard
    def is_better(self, ctx: SelectorContext) -> bool:
        return (
            ctx.L[ctx.v] == 1
            and ctx.D[ctx.v] < ctx.best
        )

    # Actions

    @action
    def initialize(
        self,
        ctx: SelectorContext,
        request: SelectInput
    ) -> None:
        ctx.p = request.p
        ctx.L = list(request.L)
        ctx.D = list(request.D)

        ctx.u = 0
        ctx.best = ctx.p
        ctx.v = 1
        ctx.tick_count = 0

    @action
    def count_tick(self, ctx: SelectorContext) -> None:
        ctx.tick_count += 1

    @action
    def update_best(self, ctx: SelectorContext) -> None:
        ctx.u = ctx.v
        ctx.best = ctx.D[ctx.v]

    @action
    def next_vertex(self, ctx: SelectorContext) -> None:
        ctx.v += 1

    @action(emit=next_tick)
    def schedule_tick(
        self,
        ctx: SelectorContext,
        emit: Emit
    ) -> None:
        emit()

    @action(emit=ret_select)
    def return_result(
        self,
        ctx: SelectorContext,
        emit: Emit
    ) -> None:
        emit(SelectResult(u=ctx.u))

    # Transitions

    on_select = transition(
        source=idle,
        event=select,
        actions=(initialize, schedule_tick),
        target=head,
    )

    on_head = transition(
        source=head,
        event=tick,
        guard=has_vertex,
        actions=(count_tick, schedule_tick),
        target=check,
    )

    on_head_end = transition(
        source=head,
        event=tick,
        otherwise=True,
        actions=(count_tick, return_result),
        target=idle,
    )

    on_better_vertex = transition(
        source=check,
        event=tick,
        guard=is_better,
        actions=(
            count_tick,
            update_best,
            next_vertex,
            schedule_tick,
        ),
        target=head,
    )

    on_other_vertex = transition(
        source=check,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            next_vertex,
            schedule_tick,
        ),
        target=head,
    )


__all__ = ["SelectorContext", "Selector"]
