"""View: отображение снимка и подтверждение шага через tick/ret_comp."""
from __future__ import annotations

from dataclasses import dataclass
from ciao import (AutomatonContext, Emit, State, ViewAutomaton, action,
                  provided_command, required_command, transition)
from ..contracts import StartInput, Frame, ControlsPresentation


@dataclass
class ViewContext(AutomatonContext):
    frame: Frame | None = None


class View(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    receiving = State()
    s_result = State()
    acknowledging = State()
    completed = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, frame: Frame) -> None: ...

    @provided_command
    def done(self, frame: Frame) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def schedule_tick(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_data(self, frame: Frame) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @action
    def remember(self, ctx: ViewContext, frame: Frame) -> None:
        ctx.frame = frame

    @action(emit=start)
    def forward_start(self, ctx: ViewContext, request: StartInput, emit: Emit) -> None:
        emit(request)

    @action(emit=render_data)
    def show_result(self, ctx: ViewContext, frame: Frame, emit: Emit) -> None:
        emit(frame)

    @action(emit=render_controls)
    def busy(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ControlsPresentation(False, False))

    @action(emit=render_controls)
    def ready(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ControlsPresentation(False, True))

    @action(emit=render_controls)
    def finished(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ControlsPresentation(True, False))

    @action(emit=schedule_tick)
    def request_ack(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=ret_comp)
    def acknowledge(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    on_start = transition(source=idle, event=start_clicked,
                          actions=(busy, forward_start), target=receiving)
    on_restart = transition(source=completed, event=start_clicked,
                            actions=(busy, forward_start), target=receiving)
    on_draw = transition(source=receiving, event=draw,
                         actions=(remember, show_result, ready), target=s_result)
    on_next = transition(source=s_result, event=next_clicked,
                         actions=(busy, request_ack), target=acknowledging)
    on_tick = transition(source=acknowledging, event=tick,
                         actions=(acknowledge,), target=receiving)
    on_done = transition(source=receiving, event=done,
                         actions=(remember, show_result, finished), target=completed)

    # Защита от повторного нажатия до обновления кнопок в очереди FIFO.
    skip_start_receiving = transition(source=receiving, event=start_clicked, target=receiving)
    skip_start_ready = transition(source=s_result, event=start_clicked, target=s_result)
    skip_start_ack = transition(source=acknowledging, event=start_clicked, target=acknowledging)
    skip_next_idle = transition(source=idle, event=next_clicked, target=idle)
    skip_next_receiving = transition(source=receiving, event=next_clicked, target=receiving)
    skip_next_ack = transition(source=acknowledging, event=next_clicked, target=acknowledging)
    skip_next_completed = transition(source=completed, event=next_clicked, target=completed)
