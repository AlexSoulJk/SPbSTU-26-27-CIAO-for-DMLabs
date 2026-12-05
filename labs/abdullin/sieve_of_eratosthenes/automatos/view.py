"""Автомат View для визуализации Решета Эратосфена."""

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

from ..contracts import ControlsPresentation, SieveSnapshot, StartInput


@dataclass
class ViewContext(AutomatonContext):
    snapshot: SieveSnapshot | None = None


class SieveView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    ready = State()
    pending = State()

    @provided_command
    def draw(self, snapshot: SieveSnapshot) -> None: ...

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(external=True)
    def render_grid(self, snapshot: SieveSnapshot) -> None: ...

    @required_command(external=True)
    def render_status(self, snapshot: SieveSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @action
    def remember(self, ctx: ViewContext, snapshot: SieveSnapshot) -> None:
        ctx.snapshot = snapshot

    @action(emits=(render_grid, render_status, render_controls))
    def show(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_grid](ctx.snapshot)
        emits[self.render_status](ctx.snapshot)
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
