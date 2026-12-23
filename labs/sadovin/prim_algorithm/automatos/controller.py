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

from random import randint

@dataclass
class ControllerContext(AutomatonContext):
    C: list[list[float]] = field(default_factory=list)
    a: list[int] = field(default_factory=list)
    b: list[float] = field(default_factory=list)
    S: set[int] = field(default_factory=set)
    T: set[tuple[int, int]] = field(default_factory=set)
    x: float = 0
    p: int = 0
    u: int = 0
    i: int = 0
    j: int = 0
    w: int = 0
    ticks: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    init = State()
    init_label = State()
    wait = State()
    round = State()
    scan = State()
    compare = State()
    update = State()
    relax = State()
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

    @required_command(text="draw(i, S, T, a, b)")
    def draw(self, snapshot: Snapshot) -> None: ...

    @guard(text="j <= p")
    def j_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.j < ctx.p

    @guard(text="C[u,j] < +inf")
    def con_exist(self, ctx: ControllerContext) -> bool:
        return ctx.C[ctx.u][ctx.j] < float('+inf')

    @guard(text="i < p - 1")
    def i_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.p - 1

    @guard(text="j !in S & b[j] < x")
    def check_if_5(self, ctx: ControllerContext) -> bool:
        return ctx.j not in ctx.S and ctx.b[ctx.j] < ctx.x

    @guard(text="j !in S & C[j, w] < b[j]")
    def check_if_7(self, ctx: ControllerContext) -> bool:
        return ctx.j not in ctx.S and ctx.C[ctx.j][ctx.w] < ctx.b[ctx.j]


    @action(text="S:= {u}, T := nill, i := 0, j := 1")
    def init_all(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.S.clear()
        ctx.T.clear()
        ctx.ticks = 0
        ctx.C = request.C
        ctx.p = len(request.C)
        ctx.a = [-1 for _ in range(ctx.p)]
        ctx.b = [float('+inf') for _ in range(ctx.p)]
        ctx.p = len(request.C)
        ctx.u = randint(0, ctx.p - 1)
        ctx.S.add(ctx.u)
        ctx.i = 0
        ctx.j = 0

    @action(text="a[j] := u, b[j] := C[u, j], j := j + 1")
    def if_2_true(self, ctx: ControllerContext) -> None:
        ctx.a[ctx.j] = ctx.u
        ctx.b[ctx.j] = ctx.C[ctx.u][ctx.j]
        ctx.j += 1

    @action(text="a[j] := 0, b[j] := +inf, j := j + 1")
    def if_2_false(self, ctx: ControllerContext) -> None:
        ctx.a[ctx.j] = -1
        ctx.b[ctx.j] = float('+inf')
        ctx.j += 1

    @action(text="j := 1, x := +inf, w := 0")
    def if_3_true(self, ctx: ControllerContext) -> None:
        ctx.j = 0
        ctx.x = float('+inf')
        ctx.w = 0

    @action(text="T := T U {{a[w], w}}, S := S U {w}, j := 1")
    def if_4_false(self, ctx: ControllerContext) -> None:
        if ctx.a[ctx.w] > ctx.w:
            ctx.T.add((ctx.w, ctx.a[ctx.w]))
        else:
            ctx.T.add((ctx.a[ctx.w], ctx.w))
        ctx.S.add(ctx.w)
        ctx.j = 0

    @action(text="w := j, x := b[j], j := j + 1")
    def if_5_true(self, ctx: ControllerContext) -> None:
        ctx.w = ctx.j
        ctx.x = ctx.b[ctx.j]
        ctx.j += 1
    
    @action(text="j := j + 1")
    def if_57_false(self, ctx: ControllerContext) -> None:
        ctx.j += 1

    @action(text="a[j] := w, b[j] := C[j,w], j := j + 1")
    def if_7_true(self, ctx: ControllerContext) -> None:
        ctx.a[ctx.j] = ctx.w
        ctx.b[ctx.j] = ctx.C[ctx.j][ctx.w]
        ctx.j += 1

    @action(text="i := i + 1")
    def next_i(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.ticks += 1
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(Snapshot(ctx.i, ctx.S, ctx.T, ctx.a, ctx.b, ctx.ticks))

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
        target=init
    )
    on_init_loop = transition(
        source=init,
        event=tick,
        guard=j_in_range,
        actions=(schedule_tick,),
        target=init_label
    )
    on_init_label_true = transition(
        source=init_label,
        event=tick,
        guard=con_exist,
        actions=(if_2_true, schedule_tick),
        target=init
    )
    on_init_label_false = transition(
        source=init_label,
        event=tick,
        otherwise=True,
        actions=(if_2_false, schedule_tick),
        target=init
    )    
    on_init_exit = transition(
        source=init,
        event=tick,
        otherwise=True,
        actions=(publish_step,),
        target=wait
    )
    on_wait = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=round
    )
    on_round_cont = transition(
        source=round,
        event=tick,
        guard=i_in_range,
        actions=(if_3_true, schedule_tick),
        target=scan
    )
    on_round_exit = transition(
        source=round,
        event=tick,
        otherwise=True,
        target=finish
    )
    on_scan_loop = transition(
        source=scan,
        event=tick,
        guard=j_in_range,
        actions=(schedule_tick,),
        target=compare
    )
    on_compare_true = transition(
        source=compare,
        event=tick,
        guard=check_if_5,
        actions=(if_5_true, schedule_tick),
        target=scan
    )
    on_compare_false = transition(
        source=compare,
        event=tick,
        otherwise=True,
        actions=(if_57_false, schedule_tick),
        target=scan
    )
    on_scan_exit = transition(
        source=scan,
        event=tick,
        otherwise=True,
        actions=(if_4_false, schedule_tick),
        target=update
    )
    on_update_loop = transition(
        source=update,
        event=tick,
        guard=j_in_range,
        actions=(schedule_tick,),
        target=relax
    )
    on_relax_true = transition(
        source=relax,
        event=tick,
        guard=check_if_7,
        actions=(if_7_true, schedule_tick),
        target=update
    )
    on_relax_false = transition(
        source=relax,
        event=tick,
        otherwise=True,
        actions=(if_57_false, schedule_tick),
        target=update
    )
    on_update_cont = transition(
        source=update,
        event=tick,
        otherwise=True,
        actions=(next_i, publish_step),
        target=wait
    )
    


__all__ = ["Controller", "ControllerContext"]
