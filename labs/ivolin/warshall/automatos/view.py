"""CIAO View: commands to UI are emitted, never calling Tk directly."""
from __future__ import annotations

from dataclasses import dataclass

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

from ..contracts import MatrixPresentation, StartInput, WarshallSnapshot


@dataclass
class WarshallViewContext(AutomatonContext):
    snapshot: WarshallSnapshot | None = None
    view_ticks: int = 0


class WarshallView(ViewAutomaton[WarshallViewContext]):
    idle = State(initial=True)
    active = State()
    painting = State()
    awaiting_frame = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: WarshallSnapshot) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command(external=True)
    def frame_presented(self) -> None: ...

    @provided_command
    def restart_ready(self) -> None: ...

    @provided_command
    def step_ready(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def next_step(self) -> None: ...

    @required_command
    def draw_completed(self) -> None: ...

    @required_command(text="следующая отрисовка")
    def continue_render(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: MatrixPresentation) -> None: ...

    @required_command(external=True)
    def allow_restart(self) -> None: ...

    @required_command(external=True)
    def allow_step(self) -> None: ...

    @action(emits=(start,))
    def request_start(self, ctx: WarshallViewContext, request: StartInput, emits: Emits) -> None:
        ctx.snapshot = None
        ctx.view_ticks = 0
        emits[self.start](request)

    @action(emits=(next_step,))
    def request_step(self, ctx: WarshallViewContext, emits: Emits) -> None:
        emits[self.next_step]()

    @action(emits=(continue_render,))
    def remember(self, ctx: WarshallViewContext, snapshot: WarshallSnapshot, emits: Emits) -> None:
        ctx.snapshot = snapshot
        emits[self.continue_render]()

    @action(emit=render_data)
    def display_frame(self, ctx: WarshallViewContext, emit: Emit) -> None:
        # Сообщаем окну, что кадр готов; не подтверждаем его раньше времени.
        ctx.view_ticks += 1
        if ctx.snapshot is None:
            raise RuntimeError("Перед отрисовкой View должен получить снимок")
        s = ctx.snapshot
        emit(
            MatrixPresentation(
                s.original, s.closure, s.intermediate, s.row, s.column,
                s.checked, s.added, s.controller_ticks, ctx.view_ticks, s.finished,
            )
        )

    @action(emit=draw_completed)
    def acknowledge_frame(self, ctx: WarshallViewContext, emit: Emit) -> None:
        # Сюда попадаем после того, как UI выдержал задержку (или сразу в headless).
        emit()

    @action(emit=allow_restart)
    def present_restart_ready(self, ctx: WarshallViewContext, emit: Emit) -> None:
        emit()

    @action(emit=allow_step)
    def present_step_ready(self, ctx: WarshallViewContext, emit: Emit) -> None:
        emit()

    on_start = transition(
        source=idle, event=start_clicked, actions=(request_start,), target=active,
    )
    on_restart = transition(
        source=active, event=start_clicked, actions=(request_start,), target=active,
    )
    on_next = transition(
        source=active, event=next_clicked, actions=(request_step,), target=active,
    )
    on_restart_ready = transition(
        source=active, event=restart_ready,
        actions=(present_restart_ready,), target=active,
    )
    on_step_ready = transition(
        source=active, event=step_ready,
        actions=(present_step_ready,), target=active,
    )
    on_draw = transition(
        source=active, event=draw, actions=(remember,), target=painting,
    )
    on_tick = transition(
        source=painting, event=tick, actions=(display_frame,), target=awaiting_frame,
    )
    on_frame_presented = transition(
        source=awaiting_frame, event=frame_presented,
        actions=(acknowledge_frame,), target=active,
    )


__all__ = ["WarshallView", "WarshallViewContext"]
