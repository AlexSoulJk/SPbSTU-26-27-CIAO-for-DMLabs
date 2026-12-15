from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ViewAutomaton,
    Emit,
    Emits,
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
    run: bool = False
    ticks: int = 0
    gticks: int = 0

class View(ViewAutomaton[ViewContext]):
    wait = State(initial=True)
    shown = State()
    finish = State()

    @provided_command
    def reset(self) -> None: ...

    @provided_command(external=True)
    def run(self) -> None: ...

    @provided_command(external=True)
    def tick(self) -> None: ...

    @provided_command
    def draw(self, req: SnapshotDraw) -> None: ...

    @provided_command
    def final_draw(self, req: SnapshotDraw) -> None: ...

    @required_command
    def reset_ctrl(self) -> None: ...

    @required_command(external=True)
    def show_reset(self) -> None: ...

    @required_command(text="show_final(k, b, e, m, P, C, ell)", external=True)
    def show_final(self, snapshot: SnapshotDraw) -> None: ...

    @required_command(text="ret_comp")
    def ret_comp(self) -> None: ...

    @required_command(text="show(k, b, e, m, P, C, ell)", external=True)
    def show(self, snapshot: SnapshotDraw) -> None: ...

    @guard(text="run")
    def is_running(self, ctx: ViewContext) -> bool:
        return ctx.run
    
    @action(text="run := True")
    def set_run(self, ctx: ViewContext) -> None:
        ctx.run = True

    @action
    def init_all(self, ctx: ViewContext, req: SnapshotDraw) -> None:
        ctx.gticks = req.ticks
        ctx.ticks += 1
        ctx.k = req.k
        ctx.b = req.b
        ctx.e = req.e
        ctx.m = req.m
        ctx.P = req.P
        ctx.C = req.C
        ctx.ell = req.ell
            

    @action(emit=show)
    def wait_shown(self, ctx: ViewContext, emit: Emit) -> None:
        emit(SnapshotDraw(ctx.k, ctx.b, ctx.e, ctx.m, ctx.P, ctx.C, ctx.ell, ctx.ticks + ctx.gticks))

    @action(emit=ret_comp)
    def shown_wait(self, ctx: ViewContext, emit: Emit) -> None:
        ctx.ticks += 1
        emit()

    @action(emit=show_final)
    def final_shown(self, ctx: ViewContext, req: SnapshotDraw, emit: Emit) -> None:
        emit(req)

    @action(text="run := False, show_reset, reset_ctrl", emits=(show_reset, reset_ctrl))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.ticks = 0
        ctx.run = False
        emits[self.show_reset]()
        emits[self.reset_ctrl]()

    on_reset_shown = transition(
        source=shown, 
        event=reset, 
        actions=(publish_reset,), 
        target=wait
    )
    on_reset_finish = transition(
        source=finish, 
        event=reset, 
        actions=(publish_reset,), 
        target=wait
    )

    on_draw_auto = transition(
        source=wait,
        event=draw,
        guard=is_running,
        actions=(init_all, wait_shown, shown_wait),
        target=wait
    )
    on_start = transition(
        source=wait,
        event=draw,
        otherwise=True,
        actions=(init_all, wait_shown),
        target=shown
    )
    on_run_shown = transition(
        source=shown,
        event=run,
        actions=(set_run, shown_wait),
        target=wait
    )
    on_run_wait = transition(
        source=wait,
        event=run,
        actions=(set_run,),
        target=wait
    )
    on_tick_wait = transition(
        source=wait,
        event=tick,
        target=wait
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
