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
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    TicksPresentation,
    TraversalMode,
    TraversalSnapshot,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: TraversalSnapshot | None = None
    can_continue: bool = False
    automatic: bool = False


class TraversalView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()
    completed = State(final=True)

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def auto_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TraversalSnapshot) -> None: ...

    @provided_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_graph(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_buffer(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_marks(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @required_command(external=True)
    def render_ticks(self, ticks: TicksPresentation) -> None: ...

    @guard
    def is_automatic(self, ctx: ViewContext) -> bool:
        return ctx.automatic

    @action(emits=(start, render_controls, render_status, render_ticks))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.can_continue = False
        ctx.automatic = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.render_ticks](TicksPresentation(0))
        emits[self.render_status](StatusPresentation("Запуск обхода графа..."))
        emits[self.start](request)

    @action
    def remember(self, ctx: ViewContext, snapshot: TraversalSnapshot) -> None:
        ctx.snapshot = snapshot
        ctx.can_continue = not ctx.automatic

    @action(emits=(render_graph, render_buffer, render_marks, render_controls, render_status, render_ticks))
    def show_step(self, ctx: ViewContext, snapshot: TraversalSnapshot, emits: Emits) -> None:
        emits[self.render_graph](snapshot)
        emits[self.render_buffer](snapshot)
        emits[self.render_marks](snapshot)
        emits[self.render_ticks](TicksPresentation(snapshot.ticks))
        enabled = not ctx.automatic
        emits[self.render_controls](ControlsPresentation(False, enabled, enabled))
        kind = "очереди" if snapshot.mode is TraversalMode.BFS else "стека"
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {len(snapshot.order)}: из {kind} T извлечена вершина u = {snapshot.u}"
            )
        )

    @action(emits=(ret_comp, render_controls))
    def resume(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.ret_comp]()

    @action
    def enable_auto(self, ctx: ViewContext) -> None:
        ctx.automatic = True

    @action(emits=(render_controls, render_status, render_ticks))
    def finish_view(self, ctx: ViewContext, ticks: TicksPresentation, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_ticks](ticks)
        emits[self.render_controls](ControlsPresentation(False, False, False))
        seq = ", ".join(str(v) for v in ctx.snapshot.order) if ctx.snapshot else ""
        emits[self.render_status](StatusPresentation(f"Обход завершён: ({seq})"))

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    on_auto_draw = transition(
        source=pending,
        event=draw,
        guard=is_automatic,
        actions=(remember, show_step, resume),
        target=pending,
    )
    on_step_draw = transition(
        source=pending,
        event=draw,
        otherwise=True,
        actions=(remember, show_step),
        target=ready,
    )
    on_next = transition(source=ready, event=next_clicked, actions=(resume,), target=pending)
    on_auto = transition(
        source=ready,
        event=auto_clicked,
        actions=(enable_auto, resume),
        target=pending,
    )
    on_done = transition(source=pending, event=done, actions=(finish_view,), target=completed)
