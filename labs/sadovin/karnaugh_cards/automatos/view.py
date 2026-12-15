from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    Emit,
    Emits,
    State,
    guard,
    ViewAutomaton,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import Snapshot


@dataclass
class ViewContext(AutomatonContext):
    n: int = 0
    r: int = 0
    c: int = 0
    i: int = 0
    j: int = 0
    val: list[bool] = field(default_factory=list)
    M: list[list[list[bool]]] = field(default_factory=list)
    run: bool = False


class View(ViewAutomaton[ViewContext]):
    view_wait = State(initial=True)
    s_map = State()

    @provided_command
    def reset(self) -> None: ...

    @provided_command(external=True)
    def run(self) -> None: ...

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @provided_command(external=True)
    def tick(self) -> None: ...

    @provided_command(external=True)
    def reset(self) -> None: ...

    @required_command
    def reset_ctrl(self) -> None: ...

    @required_command(external=True)
    def show_reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_cell(self, snapshot: Snapshot) -> None: ...

    @required_command(external=True)
    def show_map(self, M: list[list[list[bool]]]) -> None: ...

    @guard(text="run")
    def is_running(self, ctx: ViewContext) -> bool:
        #print(f"is_running -> {ctx.run}")
        return ctx.run

    @action(text="show_reset, reset_ctrl", emits=(show_reset, reset_ctrl))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.run = False
        emits[self.show_reset]()
        emits[self.reset_ctrl]()
        #print("publish_reset")

    @action(text="run := True")
    def set_run(self, ctx: ViewContext) -> None:
        ctx.run = True
        #print("set_run")

    @action(emit=show_cell, text="show_cell(i, j, val)")
    def publish_cell(self, ctx: ViewContext, snapshot: Snapshot, emit: Emit) -> None:
        ctx.i = snapshot.i
        ctx.j = snapshot.j
        ctx.val = snapshot.val
        ctx.M = snapshot.M
        ctx.n = len(snapshot.val)
        ctx.r = len(snapshot.M)
        ctx.c = len(snapshot.M[0])
        emit(snapshot)
        #print("publish_cell")

    @action(emit=show_map, text="show_map(M)")
    def publish_map(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ctx.M)
        #print("publish_map")

    @action(emit=ret_comp, text="ret_comp")
    def publish_comp(self, ctx: ViewContext, emit: Emit) -> None:
        emit()
        #print("publish_comp")


    on_reset_map = transition(
        source=s_map, 
        event=reset, 
        actions=(publish_reset,), 
        target=view_wait
    )
    on_reset_wait = transition(
        source=view_wait, 
        event=reset, 
        actions=(publish_reset,), 
        target=view_wait
    )
    on_draw_run = transition(
        source=view_wait,
        event=draw,
        guard=is_running,
        actions=(publish_cell, publish_map, publish_comp),
        target=view_wait,
    )
    on_draw = transition(
        source=view_wait,
        event=draw,
        otherwise=True,
        actions=(publish_cell,),
        target=s_map,
    )
    on_run_map = transition(
        source=s_map,
        event=run,
        actions=(set_run, publish_map, publish_comp),
        target=view_wait,
    )
    on_run_wait = transition(
        source=view_wait,
        event=run,
        actions=(set_run,),
        target=view_wait,
    )
    on_tick = transition(
        source=s_map,
        event=tick,
        actions=(publish_map, publish_comp),
        target=view_wait,
    )


__all__ = ["ViewContext", "View"]
