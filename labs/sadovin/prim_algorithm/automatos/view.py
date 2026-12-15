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
    d: Snapshot = ()
    run: bool = False


class View(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    labels = State()

    @provided_command(external=True)
    def run(self) -> None: ...

    @provided_command(external=True)
    def reset(self) -> None: ...

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @provided_command(external=True)
    def tick(self) -> None: ...

    @required_command
    def reset_ctrl(self) -> None: ...

    @required_command(external=True)
    def show_reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_graph(self, snapshot: Snapshot) -> None: ...

    @required_command(external=True)
    def show_labels(self, snapshot: Snapshot) -> None: ...

    @guard(text="run")
    def is_running(self, ctx: ViewContext) -> bool:
        return ctx.run

    @action(text="run := true")
    def set_run(self, ctx: ViewContext) -> None:
        ctx.run = True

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

    @action(text="show_reset, reset_ctrl", emits=(show_reset, reset_ctrl))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.run = False
        emits[self.show_reset]()
        emits[self.reset_ctrl]()

    on_reset_labels = transition(
        source=labels, 
        event=reset, 
        actions=(publish_reset,), 
        target=idle
    )
    on_reset_idle = transition(
        source=idle, 
        event=reset, 
        actions=(publish_reset,), 
        target=idle
    )
    on_draw_auto = transition(
        source=idle,
        event=draw,
        guard=is_running,
        actions=(init_d, publish_graph, publish_labels, publish_comp),
        target=idle
    )
    on_draw = transition(
        source=idle,
        event=draw,
        otherwise=True,
        actions=(init_d, publish_graph),
        target=labels
    )
    on_run_labels = transition(
        source=labels,
        event=run,
        actions=(set_run, publish_labels, publish_comp),
        target=idle
    )
    on_run_idle = transition(
        source=idle,
        event=run,
        actions=(set_run,),
        target=idle
    )
    on_tick_idle = transition(
        source=idle,
        event=tick,
        target=idle
    )
    on_tick = transition(
        source=labels,
        event=tick,
        actions=(publish_labels, publish_comp),
        target=idle
    )


__all__ = ["ViewContext", "View"]
