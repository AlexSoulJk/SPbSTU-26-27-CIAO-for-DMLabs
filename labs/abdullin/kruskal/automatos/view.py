"""Автомат View для визуализации алгоритма Краскала."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    Emits,
    State,
    ViewAutomaton,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    CalculationMode,
    ControlsPresentation,
    KruskalSnapshot,
    StartInput,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: KruskalSnapshot | None = None
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


class KruskalView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    ready = State()
    pending = State()
    completed = State()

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

    @guard
    def is_finished(self, ctx: ViewContext, snapshot: KruskalSnapshot) -> bool:
        return snapshot.finished

    @guard
    def is_auto_running(self, ctx: ViewContext, snapshot: KruskalSnapshot) -> bool:
        return not snapshot.finished and ctx.mode is CalculationMode.RUN_TO_COMPLETION

    @action
    def remember(self, ctx: ViewContext, snapshot: KruskalSnapshot) -> None:
        ctx.snapshot = snapshot

    @action(emits=(render_graph, render_table, render_controls))
    def show_step(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_graph](ctx.snapshot)
        emits[self.render_table](ctx.snapshot)
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=False,
                next_enabled=True,
                inputs_enabled=False,
                mode_enabled=False,
            )
        )

    @action(emits=(render_graph, render_table, render_controls, ret_comp))
    def show_auto(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_graph](ctx.snapshot)
        emits[self.render_table](ctx.snapshot)
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=False,
                next_enabled=False,
                inputs_enabled=False,
                mode_enabled=False,
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_graph, render_table, render_controls))
    def show_completed(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_graph](ctx.snapshot)
        emits[self.render_table](ctx.snapshot)
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=False,
                next_enabled=False,
                inputs_enabled=True,
                mode_enabled=True,
            )
        )

    @action(emits=(start, render_controls))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.mode = request.mode
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=False,
                next_enabled=False,
                inputs_enabled=False,
                mode_enabled=False,
            )
        )
        emits[self.start](request)

    @action(emits=(ret_comp, render_controls))
    def continue_run(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](
            ControlsPresentation(
                start_enabled=False,
                next_enabled=False,
                inputs_enabled=False,
                mode_enabled=False,
            )
        )
        emits[self.ret_comp]()

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    first_draw = transition(source=idle, event=draw, actions=(remember, show_step), target=ready)
    next_step = transition(source=ready, event=next_clicked, actions=(continue_run,), target=pending)
    draw_completed = transition(
        source=pending,
        event=draw,
        guard=is_finished,
        actions=(remember, show_completed),
        target=completed,
    )
    draw_auto = transition(
        source=pending,
        event=draw,
        guard=is_auto_running,
        actions=(remember, show_auto),
        target=pending,
    )
    draw_step = transition(
        source=pending,
        event=draw,
        otherwise=True,
        actions=(remember, show_step),
        target=ready,
    )
