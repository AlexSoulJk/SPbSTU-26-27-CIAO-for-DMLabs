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
    d: Snapshot = ()


class View(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    labels = State()

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @provided_command(external=True)
    def tick(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_graph(self, snapshot: Snapshot) -> None: ...

    @required_command(external=True)
    def show_labels(self, snapshot: Snapshot) -> None: ...

    @action(text="d := (i, S, T, a, b)")
    def init_d(self, ctx: ViewContext, snapshot: Snapshot) -> None:
        ctx.d = snapshot

    @action(emit=show_graph, text="show_graph(s)")
    def publish_graph(self, ctx: ViewContext, snapshot: Snapshot, emit: Emit) -> None:
        emit(snapshot)

    @action(emit=show_labels, text="show_labels(d)")
    def publish_labels(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ctx.d)

    @action(emit=ret_comp, text="ret_comp")
    def publish_comp(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    on_draw = transition(
        source=idle,
        event=draw,
        actions=(init_d, publish_graph),
        target=labels
    )
    on_tick = transition(
        source=labels,
        event=tick,
        actions=(publish_labels, publish_comp),
        target=idle
    )


__all__ = ["ViewContext", "View"]
