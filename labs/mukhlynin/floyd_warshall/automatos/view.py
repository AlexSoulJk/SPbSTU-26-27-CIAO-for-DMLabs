"""View управляет шагами и обновляет матрицы в Window."""

from dataclasses import dataclass

from ciao import (
    AutomatonContext, Emits, State, ViewAutomaton, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import ControlsPresentation, FloydSnapshot, SnapshotPhase, StartInput, StatusPresentation


@dataclass
class ViewContext(AutomatonContext):
    snapshot: FloydSnapshot | None = None
    can_continue: bool = False
    automatic: bool = False


class FloydView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def auto_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: FloydSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_distances(self, snapshot: FloydSnapshot) -> None: ...

    @required_command(external=True)
    def render_predecessors(self, snapshot: FloydSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @guard
    def auto_and_continuing(self, ctx: ViewContext, snapshot: FloydSnapshot) -> bool:
        return ctx.automatic and snapshot.phase in (SnapshotPhase.INITIAL, SnapshotPhase.STEP)

    @action(emits=(start, render_controls))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.start](request)

    @action
    def remember(self, ctx: ViewContext, snapshot: FloydSnapshot) -> None:
        ctx.snapshot = snapshot
        ctx.can_continue = snapshot.phase in (SnapshotPhase.INITIAL, SnapshotPhase.STEP)

    @action(emits=(render_distances, render_predecessors, render_controls, render_status))
    def show(self, ctx: ViewContext, snapshot: FloydSnapshot, emits: Emits) -> None:
        emits[self.render_distances](snapshot)
        emits[self.render_predecessors](snapshot)
        enabled = ctx.can_continue and not ctx.automatic
        emits[self.render_controls](ControlsPresentation(False, enabled, enabled))
        if snapshot.phase is SnapshotPhase.STEP:
            text = f"Промежуточная вершина {snapshot.i}; проверка пути {snapshot.j} → {snapshot.k}"
        elif snapshot.phase is SnapshotPhase.NEGATIVE_CYCLE:
            text = f"Отрицательный цикл: T[{snapshot.j}, {snapshot.j}] < 0"
        elif snapshot.phase is SnapshotPhase.INITIAL:
            text = "Матрицы инициализированы"
        else:
            text = "Алгоритм завершён"
        emits[self.render_status](StatusPresentation(text))

    @action(emits=(ret_comp, render_controls))
    def resume(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.ret_comp]()

    @action
    def set_automatic(self, ctx: ViewContext) -> None:
        ctx.automatic = True

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    on_auto_draw = transition(source=pending, event=draw, guard=auto_and_continuing, actions=(remember, show, resume), target=pending)
    on_draw = transition(source=pending, event=draw, otherwise=True, actions=(remember, show), target=ready)
    on_next = transition(source=ready, event=next_clicked, actions=(resume,), target=pending)
    on_auto = transition(source=ready, event=auto_clicked, actions=(set_automatic, resume), target=pending)
