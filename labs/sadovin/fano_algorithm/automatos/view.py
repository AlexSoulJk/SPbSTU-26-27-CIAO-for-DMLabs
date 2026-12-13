from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ViewAutomaton,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import SnapshotDraw


@dataclass
class ViewContext(AutomatonContext):
    k: int = 0
    b: int = 0
    e: int = 0
    m: int = 0
    P: list[float] = field(default_factory=list)
    C: list[list[bool | None]] = field(default_factory=list)
    ell: list[int] = field(default_factory=list)

class View(ViewAutomaton[ViewContext]):
    wait = State(initial=True)
    shown = State()
    finish = State(final=True)

    @provided_command(external=True)
    def tick(self) -> None: ...

    @provided_command
    def draw(self, req: SnapshotDraw) -> None: ...

    @provided_command
    def final_draw(self, req: SnapshotDraw) -> None: ...

    @required_command(text="show_final(k, b, e, m, P, C, ell)", external=True)
    def show_final(self, snapshot: SnapshotDraw) -> None: ...

    @required_command(text="ret_comp")
    def ret_comp(self) -> None: ...

    @required_command(text="show(k, b, e, m, P, C, ell)", external=True)
    def show(self, snapshot: SnapshotDraw) -> None: ...

    @action
    def init_all(self, ctx: ViewContext, req: SnapshotDraw) -> None:
        ctx.k = req.k
        ctx.b = req.b
        ctx.e = req.e
        ctx.m = req.m
        ctx.P = req.P
        ctx.C = req.C
        ctx.ell = req.ell
            

    @action(emit=show)
    def wait_shown(self, ctx: ViewContext, emit: Emit) -> None:
        emit(SnapshotDraw(ctx.k, ctx.b, ctx.e, ctx.m, ctx.P, ctx.C, ctx.ell))

    @action(emit=ret_comp)
    def shown_wait(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=show_final)
    def final_shown(self, ctx: ViewContext, req: SnapshotDraw, emit: Emit) -> None:
        emit(req)
    
    on_start = transition(
        source=wait,
        event=draw,
        actions=(init_all, wait_shown),
        target=shown
    )
    on_back = transition(
        source=shown,
        event=tick,
        actions=(shown_wait,),
        target=wait
    )
    on_final = transition(
        source=wait,
        event=final_draw,
        actions=(final_shown,),
        target=finish
    )

__all__ = ["View", "ViewContext"]
