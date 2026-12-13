from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    Emit,
    Emits,
    State,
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


class View(ViewAutomaton[ViewContext]):
    view_wait = State(initial=True)
    s_map = State()

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @provided_command(external=True)
    def tick(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_cell(self, snapshot: Snapshot) -> None: ...

    @required_command(external=True)
    def show_map(self, M: list[list[list[bool]]]) -> None: ...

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

    @action(emit=show_map, text="show_map(M)")
    def publish_map(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ctx.M)

    @action(emit=ret_comp, text="ret_comp")
    def publish_comp(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    on_draw = transition(
        source=view_wait,
        event=draw,
        actions=(publish_cell,),
        target=s_map,
    )
    on_tick = transition(
        source=s_map,
        event=tick,
        actions=(publish_map,publish_comp),
        target=view_wait,
    )


__all__ = ["ViewContext", "View"]
