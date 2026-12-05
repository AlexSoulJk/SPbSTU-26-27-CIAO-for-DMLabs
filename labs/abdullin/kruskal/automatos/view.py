"""Автомат View для визуализации алгоритма Краскала."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    Emits,
    State,
    ViewAutomaton,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import ControlsPresentation, KruskalSnapshot, StartInput


@dataclass
class ViewContext(AutomatonContext):
    snapshot: KruskalSnapshot | None = None


class KruskalView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    ready = State()
    pending = State()

    @provided_command
    def draw(self, snapshot: KruskalSnapshot) -> None: ...

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(external=True)
    def render_graph(self, snapshot: KruskalSnapshot) -> None: ...

    @required_command(external=True)
    def render_table(self, snapshot: KruskalSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @action
    def remember(self, ctx: ViewContext, snapshot: KruskalSnapshot) -> None:
        ctx.snapshot = snapshot

    @action(emits=(render_graph, render_table, render_controls))
    def show(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_graph](ctx.snapshot)
        emits[self.render_table](ctx.snapshot)
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=ctx.snapshot.finished,
                next_enabled=not ctx.snapshot.finished,
            )
        )

    @action(emits=(start, render_controls))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False))
        emits[self.start](request)

    @action(emits=(ret_comp, render_controls))
    def continue_run(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False))
        emits[self.ret_comp]()

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    first_draw = transition(source=idle, event=draw, actions=(remember, show), target=ready)
    next_step = transition(source=ready, event=next_clicked, actions=(continue_run,), target=pending)
    following_draw = transition(source=pending, event=draw, actions=(remember, show), target=ready)
    restart = transition(source=ready, event=start_clicked, actions=(begin,), target=pending)
