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

from ..contracts import Snapshot, StartInput


@dataclass
class ControllerContext(AutomatonContext):
    val: list[bool] = field(default_factory=list)
    M: list[list[list[bool]]] = field(default_factory=list)
    n: int = 0
    k: int = 0
    r: int = 0
    c: int = 0
    i: int = 0
    j: int = 0
    ticks: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    for_i = State()
    for_j = State()
    wait = State()
    finish = State()

    @provided_command
    def reset(self) -> None: ...

    @provided_command(external=True)
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(i, j, val, M)")
    def draw(self, snapshot: Snapshot) -> None: ...

    @guard(text="i < r")
    def i_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.r

    @guard(text="j < c")
    def j_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.j < ctx.c

    @action(text="k := n div 2, r := 2^k, c := 2^(k + n mod 2), i := 0")
    def init_all(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.ticks = 0
        ctx.n = request.n
        ctx.k = ctx.n // 2
        ctx.r = 2**ctx.k 
        ctx.c = 2**(ctx.k + (ctx.n % 2))
        ctx.i = 0
        ctx.M = [[[] for _ in range(ctx.c)] for _ in range(ctx.r)]
        ctx.val = []

    @action(text="j := 0")
    def begin_j(self, ctx: ControllerContext) -> None:
        ctx.j = 0

    @action(text="val := G(i)G(j), M[i, j] := val")
    def create_val(self, ctx: ControllerContext) -> None:
        p1 = ctx.i ^ (ctx.i >> 1)
        p2 = ctx.j ^ (ctx.j >> 1)
        row_bits = ctx.n // 2
        col_bits = ctx.n - row_bits
        ctx.val = [bool((p1 >> k) & 1) for k in range(row_bits)]
        ctx.val.extend(bool((p2 >> k) & 1) for k in range(col_bits))
        ctx.M[ctx.i][ctx.j] = ctx.val

    @action(text="i := i + 1")
    def next_i(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action(text="j := j + 1")
    def next_j(self, ctx: ControllerContext) -> None:
        ctx.j += 1

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.ticks += 1
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(Snapshot(ctx.i, ctx.j, ctx.val, ctx.M, ctx.ticks))

    on_reset_wait = transition(
        source=wait, 
        event=reset, 
        target=idle
    )
    on_reset_finish = transition(
        source=finish, 
        event=reset, 
        target=idle
    )
    on_start = transition(
        source=idle,
        event=start,
        actions=(init_all, schedule_tick),
        target=for_i
    )
    on_i_step = transition(
        source=for_i,
        event=tick,
        guard=i_in_range,
        actions=(begin_j, schedule_tick),
        target=for_j
    )
    on_i_exit = transition(
        source=for_i,
        event=tick,
        otherwise=True,
        target=finish
    )
    on_j_step = transition(
        source=for_j,
        event=tick,
        guard=j_in_range,
        actions=(create_val, publish_step),
        target=wait
    )
    on_j_exit = transition(
        source=for_j,
        event=tick,
        otherwise=True,
        actions=(next_i, schedule_tick),
        target=for_i
    )
    on_ret_comp = transition(
        source=wait,
        event=ret_comp,
        actions=(next_j, schedule_tick),
        target=for_j
    )


__all__ = ["Controller", "ControllerContext"]
