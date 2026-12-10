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

from ..contracts import StartInput, StepKind, WarshallSnapshot


@dataclass
class ControllerContext(AutomatonContext):
    """Переменные отчёта: R, T, n, i, j, k и служебные поля шага."""

    relation: list[list[int]] = field(default_factory=list)
    matrix: list[list[int]] = field(default_factory=list)
    n: int = 0
    i: int = 0
    j: int = 0
    k: int = 0
    done_k: int = 0
    changed: bool = False


class Controller(ControllerAutomaton[ControllerContext]):
    """Строит транзитивное замыкание: одна итерация цикла k на каждый tick."""

    idle = State(initial=True)
    for_i = State()
    for_j = State()
    for_k = State()
    wait = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(T, i, j, k)")
    def draw(self, snapshot: WarshallSnapshot) -> None: ...

    @guard(text="i <= n")
    def i_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.i <= ctx.n

    @guard(text="j <= n")
    def j_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.j <= ctx.n

    @guard(text="k <= n")
    def k_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.k <= ctx.n

    @action(text="T := R; i := 1")
    def init_matrix(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.relation = [list(row) for row in request.relation]
        ctx.matrix = [list(row) for row in request.relation]
        ctx.n = len(request.relation)
        ctx.i = 1
        ctx.j = ctx.k = ctx.done_k = 0
        ctx.changed = False

    @action(text="j := 1")
    def begin_j(self, ctx: ControllerContext) -> None:
        ctx.j = 1

    @action(text="k := 1")
    def begin_k(self, ctx: ControllerContext) -> None:
        ctx.k = 1

    @action(text="i := i + 1")
    def next_i(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action(text="j := j + 1")
    def next_j(self, ctx: ControllerContext) -> None:
        ctx.j += 1

    @action(text="T[j, k] := T[j, k] ∨ T[j, i] & T[i, k]")
    def update_cell(self, ctx: ControllerContext) -> None:
        old = ctx.matrix[ctx.j - 1][ctx.k - 1]
        new = int(
            bool(old)
            or (
                bool(ctx.matrix[ctx.j - 1][ctx.i - 1])
                and bool(ctx.matrix[ctx.i - 1][ctx.k - 1])
            )
        )
        ctx.matrix[ctx.j - 1][ctx.k - 1] = new
        ctx.done_k = ctx.k
        ctx.changed = new != old

    @action(text="k := k + 1")
    def advance_k(self, ctx: ControllerContext) -> None:
        ctx.k += 1

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            WarshallSnapshot(
                tuple(tuple(row) for row in ctx.matrix),
                ctx.i,
                ctx.j,
                ctx.done_k,
                StepKind.UPDATE if ctx.changed else StepKind.KEEP,
            )
        )

    @action(emit=draw)
    def publish_finish(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            WarshallSnapshot(
                tuple(tuple(row) for row in ctx.matrix),
                0,
                0,
                0,
                StepKind.FINISH,
            )
        )

    on_start = transition(
        source=idle,
        event=start,
        actions=(init_matrix, schedule_tick),
        target=for_i,
    )
    on_i_step = transition(
        source=for_i,
        event=tick,
        guard=i_in_range,
        actions=(begin_j, schedule_tick),
        target=for_j,
    )
    on_i_exit = transition(
        source=for_i,
        event=tick,
        otherwise=True,
        actions=(publish_finish,),
        target=finish,
    )
    on_j_step = transition(
        source=for_j,
        event=tick,
        guard=j_in_range,
        actions=(begin_k, schedule_tick),
        target=for_k,
    )
    on_j_exit = transition(
        source=for_j,
        event=tick,
        otherwise=True,
        actions=(next_i, schedule_tick),
        target=for_i,
    )
    on_k_step = transition(
        source=for_k,
        event=tick,
        guard=k_in_range,
        actions=(update_cell, advance_k, publish_step),
        target=wait,
    )
    on_k_exit = transition(
        source=for_k,
        event=tick,
        otherwise=True,
        actions=(next_j, schedule_tick),
        target=for_j,
    )
    on_ret_comp = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=for_k,
    )
    on_reset_waiting = transition(source=wait, event=reset, target=idle)
    on_reset_finished = transition(source=finish, event=reset, target=idle)


__all__ = ["Controller", "ControllerContext"]
