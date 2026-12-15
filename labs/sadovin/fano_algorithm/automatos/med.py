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

from ..contracts import SnapshotMed


@dataclass
class MedContext(AutomatonContext):
    P: list[float] = field(default_factory=list)
    Sb: float = 0
    Se: float = 0
    d: float = 0
    n: int = 0 
    b: int = 0
    e: int = 0
    i: int = 0
    m: int = 0
    ticks: int = 0

class MedController(ControllerAutomaton[MedContext]):
    idle = State(initial=True)
    sum = State()
    rep = State()

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def med(self, req: SnapshotMed) -> None: ...

    @required_command(text="ret_med(m)")
    def ret_med(self, m: int, ticks: int) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @guard(text="i <= e - 1")
    def for_sum(self, ctx: MedContext) -> bool:
        return ctx.i <= ctx.e

    @guard(text="abs(Sb- Se) < d")
    def for_rep(self, ctx: MedContext) -> bool:
        return abs(ctx.Sb - ctx.Se) < ctx.d

    @action(text="Sb := 0, i := b")
    def init_all(self, ctx: MedContext, req: SnapshotMed) -> None:
        ctx.ticks = 0
        ctx.Se = 0
        ctx.b = req.b
        ctx.e = req.e
        ctx.P = req.P
        ctx.Sb = 0
        ctx.i = ctx.b

    @action(text="Sb := Sb + P[i], i := i + 1")
    def i_in_range(self, ctx: MedContext) -> None:
        ctx.Sb += ctx.P[ctx.i]
        ctx.i += 1

    @action(text="m := e, d := abs(Sb - Se), m := m - 1, Sb := Sb - P[m], Se := Se + P[m]")
    def for_sum_exit(self, ctx: MedContext) -> None:
        ctx.m = ctx.e
        ctx.d = abs(ctx.Sb - ctx.Se)
        ctx.Sb -= ctx.P[ctx.m]
        ctx.Se += ctx.P[ctx.m]
        ctx.m -= 1

    @action(text="d := abs(Sb - Se),  m := m - 1, Sb := Sb - P[m], Se := Se + P[m]")
    def rep_range(self, ctx: MedContext) -> None:
        ctx.d = abs(ctx.Sb - ctx.Se)
        ctx.Sb -= ctx.P[ctx.m]
        ctx.Se += ctx.P[ctx.m]
        ctx.m -= 1

    @action(emit=ret_med, text="ret_med(m)")
    def rep_exit(self, ctx: MedContext, emit: Emit) -> None:
        emit(ctx.m + 1, ctx.ticks)

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: MedContext, emit: Emit) -> None:
        ctx.ticks += 1
        emit()
    
    on_start = transition(
        source=idle,
        event=med,
        actions=(init_all, schedule_tick),
        target=sum
    )
    on_for_sum = transition(
        source=sum,
        event=tick,
        guard=for_sum,
        actions=(i_in_range, schedule_tick),
        target=sum
    )
    on_exit_sum = transition(
        source=sum,
        event=tick,
        otherwise=True,
        actions=(for_sum_exit, schedule_tick),
        target=rep
    )
    on_rep_for = transition(
        source=rep,
        event=tick,
        guard=for_rep,
        actions=(rep_range, schedule_tick),
        target=rep
    )
    on_exit_rep = transition(
        source=rep,
        event=tick,
        otherwise=True,
        actions=(rep_exit,),
        target=idle
    )

__all__ = ["MedController", "MedContext"]
