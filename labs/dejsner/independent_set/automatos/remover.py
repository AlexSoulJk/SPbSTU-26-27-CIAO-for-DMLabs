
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

from ..contracts import RemoveInput, RemoveResult


@dataclass
class RemoverContext(AutomatonContext):
    p: int = 0
    u: int = 0

    A: list[list[int]] = field(default_factory=list)
    L: list[int] = field(default_factory=list)
    D: list[int] = field(default_factory=list)

    cnt: int = 0
    v: int = 1
    x: int = 1

    tick_count: int = 0


class Remover(ControllerAutomaton[RemoverContext]):

    # States

    idle = State(initial=True)
    delHead = State()
    delIf = State()
    updHead = State()
    updIf = State()

    # Input commands

    @provided_command
    def remove(self, request: RemoveInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    # Output commands

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def ret_remove(self, result: RemoveResult) -> None: ...

    # Guards

    @guard
    def has_vertex(self, ctx: RemoverContext) -> bool:
        return ctx.v <= ctx.p

    @guard
    def should_remove(self, ctx: RemoverContext) -> bool:
        return (
            ctx.L[ctx.v] == 1
            and (
                ctx.v == ctx.u
                or ctx.A[ctx.u][ctx.v] == 1
            )
        )

    @guard
    def has_neighbor(self, ctx: RemoverContext) -> bool:
        return ctx.x <= ctx.p

    @guard
    def should_update(self, ctx: RemoverContext) -> bool:
        return (
            ctx.L[ctx.x] == 1
            and ctx.A[ctx.v][ctx.x] == 1
        )

    # Actions

    @action
    def initialize(
        self,
        ctx: RemoverContext,
        request: RemoveInput
    ) -> None:
        ctx.p = request.p
        ctx.u = request.u

        ctx.A = [list(row) for row in request.A]
        ctx.L = list(request.L)
        ctx.D = list(request.D)

        ctx.cnt = request.cnt

        ctx.v = 1
        ctx.x = 1
        ctx.tick_count = 0

    @action
    def count_tick(self, ctx: RemoverContext) -> None:
        ctx.tick_count += 1

    @action
    def delete_vertex(self, ctx: RemoverContext) -> None:
        ctx.L[ctx.v] = 0
        ctx.cnt -= 1
        ctx.x = 1

    @action
    def decrease_degree(self, ctx: RemoverContext) -> None:
        ctx.D[ctx.x] -= 1

    @action
    def next_vertex(self, ctx: RemoverContext) -> None:
        ctx.v += 1

    @action
    def next_neighbor(self, ctx: RemoverContext) -> None:
        ctx.x += 1

    @action(emit=next_tick)
    def schedule_tick(
        self,
        ctx: RemoverContext,
        emit: Emit
    ) -> None:
        emit()

    @action(emit=ret_remove)
    def return_result(
        self,
        ctx: RemoverContext,
        emit: Emit
    ) -> None:
        emit(
            RemoveResult(
                L=tuple(ctx.L),
                D=tuple(ctx.D),
                cnt=ctx.cnt,
            )
        )

    # Transitions

    on_remove = transition(
        source=idle,
        event=remove,
        actions=(initialize, schedule_tick),
        target=delHead,
    )

    on_del_head = transition(
        source=delHead,
        event=tick,
        guard=has_vertex,
        actions=(count_tick, schedule_tick),
        target=delIf,
    )

    on_del_head_end = transition(
        source=delHead,
        event=tick,
        otherwise=True,
        actions=(count_tick, return_result),
        target=idle,
    )

    on_delete_vertex = transition(
        source=delIf,
        event=tick,
        guard=should_remove,
        actions=(
            count_tick,
            delete_vertex,
            schedule_tick,
        ),
        target=updHead,
    )

    on_skip_vertex = transition(
        source=delIf,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            next_vertex,
            schedule_tick,
        ),
        target=delHead,
    )

    on_upd_head = transition(
        source=updHead,
        event=tick,
        guard=has_neighbor,
        actions=(count_tick, schedule_tick),
        target=updIf,
    )

    on_upd_head_end = transition(
        source=updHead,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            next_vertex,
            schedule_tick,
        ),
        target=delHead,
    )

    on_update_degree = transition(
        source=updIf,
        event=tick,
        guard=should_update,
        actions=(
            count_tick,
            decrease_degree,
            next_neighbor,
            schedule_tick,
        ),
        target=updHead,
    )

    on_skip_neighbor = transition(
        source=updIf,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            next_neighbor,
            schedule_tick,
        ),
        target=updHead,
    )


__all__ = ["RemoverContext", "Remover"]
