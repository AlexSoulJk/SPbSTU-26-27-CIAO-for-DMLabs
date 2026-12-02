"""CIAO View: каждый draw преобразуется в два реальных View.tick."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import (
    AutomatonContext, Emit, State, ViewAutomaton, action,
    provided_command, required_command, transition,
)
from ..contracts import DegreePresentation, DegreeSnapshot, StartInput


@dataclass
class DegreeViewContext(AutomatonContext):
    snapshot: DegreeSnapshot | None = None
    view_ticks: int = 0


class DegreeView(ViewAutomaton[DegreeViewContext]):
    idle = State(initial=True)
    active = State()
    draw_list = State()
    draw_graph = State()
    awaiting_frame = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def frame_presented(self) -> None: ...

    @provided_command
    def draw(self, snapshot: DegreeSnapshot) -> None: ...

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
    def render_data(self, presentation: DegreePresentation) -> None: ...

    @required_command(external=True)
    def allow_restart(self) -> None: ...

    @required_command(external=True)
    def allow_step(self) -> None: ...

    @action(emit=start)
    def request_start(self, ctx: DegreeViewContext, request: StartInput, emit: Emit) -> None:
        ctx.view_ticks = 0
        ctx.snapshot = None
        emit(request)

    @action(emit=next_step)
    def request_step(self, ctx: DegreeViewContext, emit: Emit) -> None:
        emit()

    @action(emit=continue_render)
    def remember(self, ctx: DegreeViewContext, snapshot: DegreeSnapshot, emit: Emit) -> None:
        ctx.snapshot = snapshot
        emit()

    @action(emit=continue_render)
    def draw_list_tick(self, ctx: DegreeViewContext, emit: Emit) -> None:
        ctx.view_ticks += 1
        emit()

    @action(emit=render_data)
    def draw_graph_tick(self, ctx: DegreeViewContext, emit: Emit) -> None:
        ctx.view_ticks += 1
        if ctx.snapshot is None:
            raise RuntimeError("View.tick не получил snapshot")
        emit(DegreePresentation(ctx.snapshot, ctx.view_ticks))

    @action(emit=draw_completed)
    def acknowledge(self, ctx: DegreeViewContext, emit: Emit) -> None:
        emit()

    @action(emit=allow_restart)
    def notify_restart(self, ctx: DegreeViewContext, emit: Emit) -> None:
        emit()

    @action(emit=allow_step)
    def notify_step(self, ctx: DegreeViewContext, emit: Emit) -> None:
        emit()

    on_start = transition(source=idle, event=start_clicked,
                          actions=(request_start,), target=active)
    on_restart = transition(source=active, event=start_clicked,
                            actions=(request_start,), target=active)
    on_step = transition(source=active, event=next_clicked,
                         actions=(request_step,), target=active)
    on_draw = transition(source=active, event=draw,
                         actions=(remember,), target=draw_list)
    on_list_tick = transition(source=draw_list, event=tick,
                              actions=(draw_list_tick,), target=draw_graph)
    on_graph_tick = transition(source=draw_graph, event=tick,
                               actions=(draw_graph_tick,), target=awaiting_frame)
    on_presented = transition(source=awaiting_frame, event=frame_presented,
                              actions=(acknowledge,), target=active)
    on_restart_ready = transition(source=active, event=restart_ready,
                                  actions=(notify_restart,), target=active)
    on_step_ready = transition(source=active, event=step_ready,
                               actions=(notify_step,), target=active)
