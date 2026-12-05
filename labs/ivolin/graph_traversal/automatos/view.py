"""View-автомат: два CIAO tick на одну извлечённую вершину."""
from __future__ import annotations

from dataclasses import dataclass
from ciao import (
    AutomatonContext, Emit, Emits, State, ViewAutomaton, action,
    provided_command, required_command, transition,
)
from ..contracts import StartInput, TraversalPresentation, TraversalSnapshot


@dataclass
class TraversalViewContext(AutomatonContext):
    snapshot: TraversalSnapshot | None = None
    view_ticks: int = 0


class TraversalView(ViewAutomaton[TraversalViewContext]):
    idle = State(initial=True)
    active = State()
    draw_queue = State()
    draw_marks = State()
    awaiting_frame = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def frame_presented(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TraversalSnapshot) -> None: ...

    @provided_command
    def complete(self, snapshot: TraversalSnapshot) -> None: ...

    @provided_command
    def tick(self) -> None: ...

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

    @required_command
    def continue_render(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: TraversalPresentation) -> None: ...

    @required_command(external=True)
    def render_final(self, presentation: TraversalPresentation) -> None: ...

    @required_command(external=True)
    def allow_restart(self) -> None: ...

    @required_command(external=True)
    def allow_step(self) -> None: ...

    @action(emit=start)
    def request_start(self, ctx: TraversalViewContext, request: StartInput, emit: Emit) -> None:
        ctx.snapshot = None
        ctx.view_ticks = 0
        emit(request)

    @action(emit=next_step)
    def request_step(self, ctx: TraversalViewContext, emit: Emit) -> None:
        emit()

    @action(emit=continue_render)
    def remember(self, ctx: TraversalViewContext, snapshot: TraversalSnapshot, emit: Emit) -> None:
        ctx.snapshot = snapshot
        emit()

    @action(emit=continue_render)
    def draw_queue_tick(self, ctx: TraversalViewContext, emit: Emit) -> None:
        ctx.view_ticks += 1
        emit()

    @action(emit=render_data)
    def draw_marks_tick(self, ctx: TraversalViewContext, emit: Emit) -> None:
        ctx.view_ticks += 1
        if ctx.snapshot is None:
            raise RuntimeError("View.tick без snapshot")
        emit(TraversalPresentation(ctx.snapshot, ctx.view_ticks))

    @action(emit=draw_completed)
    def acknowledge(self, ctx: TraversalViewContext, emit: Emit) -> None:
        emit()

    # Controller.complete is not a draw frame: it MUST NOT trigger frame_presented.
    @action(emit=render_final)
    def show_completed(self, ctx: TraversalViewContext, snapshot: TraversalSnapshot, emit: Emit) -> None:
        ctx.snapshot = snapshot
        emit(TraversalPresentation(snapshot, ctx.view_ticks))

    @action(emit=allow_restart)
    def notify_restart(self, ctx: TraversalViewContext, emit: Emit) -> None:
        emit()

    @action(emit=allow_step)
    def notify_step(self, ctx: TraversalViewContext, emit: Emit) -> None:
        emit()

    on_start = transition(source=idle, event=start_clicked, actions=(request_start,), target=active)
    on_restart = transition(source=active, event=start_clicked, actions=(request_start,), target=active)
    on_next = transition(source=active, event=next_clicked, actions=(request_step,), target=active)
    on_draw = transition(source=active, event=draw, actions=(remember,), target=draw_queue)
    on_queue_tick = transition(source=draw_queue, event=tick, actions=(draw_queue_tick,), target=draw_marks)
    on_marks_tick = transition(source=draw_marks, event=tick, actions=(draw_marks_tick,), target=awaiting_frame)
    on_ack = transition(source=awaiting_frame, event=frame_presented, actions=(acknowledge,), target=active)
    on_complete = transition(source=active, event=complete, actions=(show_completed,), target=active)
    on_restart_ready = transition(source=active, event=restart_ready, actions=(notify_restart,), target=active)
    on_step_ready = transition(source=active, event=step_ready, actions=(notify_step,), target=active)
