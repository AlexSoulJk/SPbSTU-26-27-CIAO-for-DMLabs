"""View публикует кадр и ожидает разрешение перейти к следующему."""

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

from ..contracts import ControlsPresentation, GraphSnapshot, StartInput


@dataclass
class ViewContext(AutomatonContext):
    snapshot: GraphSnapshot | None = None


class TraversalView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    show_frontier = State()
    show_marks = State()
    ready = State()
    finished = State()
    reset_pending = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset_completed(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def render_graph(self, snapshot: GraphSnapshot) -> None: ...

    @required_command(external=True)
    def render_frontier(self, snapshot: GraphSnapshot) -> None: ...

    @required_command(external=True)
    def render_marks(self, snapshot: GraphSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def clear_window(self) -> None: ...

    @guard
    def last_frame(self, ctx: ViewContext) -> bool:
        assert ctx.snapshot is not None
        return ctx.snapshot.finished

    @action(emits=(render_controls, start))
    def launch(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.start](request)

    @action(emits=(render_graph, next_tick))
    def display_graph(self, ctx: ViewContext, snapshot: GraphSnapshot, emits: Emits) -> None:
        ctx.snapshot = snapshot
        emits[self.render_graph](snapshot)
        emits[self.next_tick]()

    @action(emits=(render_frontier, next_tick))
    def display_frontier(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_frontier](ctx.snapshot)
        emits[self.next_tick]()

    @action(emits=(render_marks, render_controls))
    def display_marks(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_marks](ctx.snapshot)
        emits[self.render_controls](ControlsPresentation(False, not ctx.snapshot.finished, True))

    @action(emits=(render_controls, ret_comp))
    def request_step(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.ret_comp]()

    @action(emits=(render_controls, reset))
    def request_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.reset]()

    @action(emits=(clear_window, render_controls))
    def display_reset(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.snapshot = None
        emits[self.clear_window]()
        emits[self.render_controls](ControlsPresentation(True, False, True))

    on_start = transition(source=idle, event=start_clicked, actions=(launch,), target=pending)
    on_draw = transition(source=pending, event=draw, actions=(display_graph,), target=show_frontier)
    on_frontier = transition(source=show_frontier, event=tick, actions=(display_frontier,), target=show_marks)
    show_complete = transition(
        source=show_marks, event=tick, guard=last_frame, actions=(display_marks,), target=finished,
    )
    show_ready = transition(source=show_marks, event=tick, otherwise=True, actions=(display_marks,), target=ready)
    on_step = transition(source=ready, event=step_clicked, actions=(request_step,), target=pending)
    reset_from_idle = transition(source=idle, event=reset_clicked, actions=(request_reset,), target=reset_pending)
    reset_from_ready = transition(source=ready, event=reset_clicked, actions=(request_reset,), target=reset_pending)
    reset_from_end = transition(source=finished, event=reset_clicked, actions=(request_reset,), target=reset_pending)
    reset_done = transition(source=reset_pending, event=reset_completed, actions=(display_reset,), target=idle)

    # Второе нажатие может попасть в FIFO до того, как окно отключит кнопки.
    pending_start = transition(source=pending, event=start_clicked, target=pending)
    pending_step = transition(source=pending, event=step_clicked, target=pending)
    pending_reset = transition(source=pending, event=reset_clicked, target=pending)
    resetting_start = transition(source=reset_pending, event=start_clicked, target=reset_pending)
    resetting_step = transition(source=reset_pending, event=step_clicked, target=reset_pending)
    resetting_reset = transition(source=reset_pending, event=reset_clicked, target=reset_pending)
