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

from ..contracts import SnapshotMed, SnapshotDraw, StartInput


@dataclass
class ControllerContext(AutomatonContext):
    P: list[float] = field(default_factory=list)
    C: list[list[bool | None]] = field(default_factory=list)
    ell: list[int] = field(default_factory=list)
    SB: list[int] = field(default_factory=list)
    SE: list[int] = field(default_factory=list)
    SK: list[int] = field(default_factory=list)
    L: int = 0
    n: int = 0
    sp: int = 0
    b: int = 0
    e: int = 0
    k: int = 0
    m: int = 0
    i: int = 0
    ticks: int = 0

class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    pop = State()
    wait_med = State()
    wait_dr = State()
    fill = State()
    finish = State()

    @provided_command
    def reset(self) -> None: ...
    
    @provided_command(external=True)
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...
    
    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def ret_med(self, m: int, ticks: int) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(k, b, e, m, P, C, ell)")
    def draw(self, snapshot: SnapshotDraw) -> None: ...

    @required_command(text="med(b, e, P)")
    def med(self, snapshot: SnapshotMed) -> None: ...

    @required_command(text="final_draw(k, b, e, m, P, C, ell)")
    def final_draw(self, snapshot: SnapshotDraw) -> None: ...

    @guard(text="sp >= 1 & SE[sp] = SB[sp]")
    def pop_if_right(self, ctx: ControllerContext) -> bool:
        return ctx.sp >= 0 and ctx.SE[ctx.sp] == ctx.SB[ctx.sp]

    @guard(text="sp >= 1 & SE[sp] > SB[sp]")
    def pop_if_left(self, ctx: ControllerContext) -> bool:
        return ctx.sp >= 0 and ctx.SE[ctx.sp] > ctx.SB[ctx.sp]

    @guard(text="i <= e")
    def i_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.i <= ctx.e

    @action(text="sp := 1, Sb[1] := 1, SE[1] := n, SK[1] := 0")
    def init_all(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.ticks = 0
        ctx.P = request.P
        ctx.sp = 0
        ctx.n = len(request.P)
        ctx.L = ctx.n - 1
        ctx.C = [[None for _ in range(ctx.L)] for _ in range(ctx.n)]
        ctx.ell = [0 for _ in range(ctx.n)]
        ctx.SB = [0 for _ in range(ctx.n)]
        ctx.SE = [0 for _ in range(ctx.n)]
        ctx.SK = [0 for _ in range(ctx.n)]
        ctx.SB[0] = 0
        ctx.SE[0] = ctx.n - 1
        #print(ctx.n, ctx.sp, ctx.SB, ctx.SE)

    @action(text="b := SB[sp], e := SE[sp], k:= SK[sp] + 1, sp := sp - 1")
    def pop_if_left_act(self, ctx: ControllerContext) -> None:
        ctx.b = ctx.SB[ctx.sp]
        ctx.e = ctx.SE[ctx.sp]
        ctx.k = ctx.SK[ctx.sp] + 1
        ctx.sp -= 1
        #print(ctx.n, ctx.sp, ctx.SB, ctx.SE)

    @action(emit = med)
    def call_med(self, ctx:ControllerContext, emit: Emit) -> None: 
        emit(SnapshotMed(ctx.b, ctx.e, ctx.P))

    @action(text="ell[SB[sp]] := SK[sp], sp := sp - 1")
    def pop_if_right_act(self, ctx: ControllerContext) -> None:
        ctx.ell[ctx.SB[ctx.sp]] = ctx.SK[ctx.sp]
        ctx.sp -= 1

    @action(text="i := b")
    def init_i(self, ctx: ControllerContext, m: int, ticks: int) -> None:
        ctx.i = ctx.b
        ctx.m = m
        ctx.ticks += ticks

    @action(text="i := i + 1")
    def next_i(self, ctx: ControllerContext) -> None:
        ctx.C[ctx.i][ctx.k-1] = (ctx.i > ctx.m)
        ctx.i += 1

    @action(text="sp := sp + 1, Sb[sp] := m + 1, SE[sp] := e, SK[sp] := k, sp := sp + 1, SB[sp] := b, SE[sp] := m, SK[sp] := k")
    def big_for_exit(self, ctx: ControllerContext) -> None:
        ctx.sp += 1
        ctx.SB[ctx.sp] = ctx.m + 1
        ctx.SE[ctx.sp] = ctx.e
        ctx.SK[ctx.sp] = ctx.k
        ctx.sp += 1
        ctx.SB[ctx.sp] = ctx.b
        ctx.SE[ctx.sp] = ctx.m
        ctx.SK[ctx.sp] = ctx.k
        #print("draw", ctx.b, ctx.e, ctx.m, ctx.sp, ctx.SB, ctx.SE)
    
    @action(emit=final_draw)
    def call_final_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(SnapshotDraw(ctx.k, ctx.b, ctx.e, ctx.m, ctx.P, ctx.C, ctx.ell, ctx.ticks))
    @action(emit=draw)
    def call_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(SnapshotDraw(ctx.k, ctx.b, ctx.e, ctx.m, ctx.P, ctx.C, ctx.ell, ctx.ticks))
        #print("draw", ctx.b, ctx.e, ctx.m, ctx.sp, ctx.SB, ctx.SE)

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.ticks += 1
        emit()

    on_start = transition(
        source=idle,
        event=start,
        actions=(init_all, schedule_tick),
        target=pop
    )
    pop_left = transition(
        source=pop,
        event=tick,
        guard=pop_if_left,
        actions=(pop_if_left_act, call_med),
        target=wait_med
    )
    pop_right = transition(
        source=pop,
        event=tick,
        guard=pop_if_right,
        actions=(pop_if_right_act, schedule_tick),
        target=pop
    )
    pop_exit = transition(
        source=pop,
        event=tick,
        otherwise=True,
        actions=(call_final_draw,),
        target=finish
    )
    on_med = transition(
        source=wait_med,
        event=ret_med,
        actions=(init_i, schedule_tick),
        target=fill
    )
    fill_if = transition(
        source=fill,
        event = tick,
        guard=i_in_range,
        actions=(next_i, schedule_tick),
        target=fill
    )
    fill_else = transition(
        source=fill,
        event = tick,
        otherwise=True,
        actions=(big_for_exit, call_draw),
        target=wait_dr
    )
    dr_complete = transition(
        source=wait_dr,
        event = ret_comp,
        actions=(schedule_tick,),
        target=pop
    )
    on_reset_wait = transition(
        source=wait_dr, 
        event=reset, 
        target=idle
    )
    on_reset_finish = transition(
        source=finish, 
        event=reset, 
        target=idle
    )


__all__ = ["Controller", "ControllerContext"]
