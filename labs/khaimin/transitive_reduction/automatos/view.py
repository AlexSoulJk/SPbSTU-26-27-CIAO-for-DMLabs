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
    ReductionPhase,
    ReductionSnapshot,
    StartInput,
    StatusPresentation,
    TicksPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: ReductionSnapshot | None = None
    can_continue: bool = False
    automatic: bool = False


class TransRedView(ViewAutomaton[ViewContext]):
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
    def draw(self, snapshot: ReductionSnapshot) -> None: ...

    @provided_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_matrices(self, snapshot: ReductionSnapshot) -> None: ...

    @required_command(external=True)
    def render_graph(self, snapshot: ReductionSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @required_command(external=True)
    def render_ticks(self, ticks: TicksPresentation) -> None: ...

    @guard
    def is_automatic(self, ctx: ViewContext) -> bool:
        return ctx.automatic

    @staticmethod
    def _status_text(snapshot: ReductionSnapshot) -> str:
        if snapshot.phase is ReductionPhase.COPY:
            return f"Фаза 1 (копирование A → C): скопирована строка i = {snapshot.i}"
        if snapshot.phase is ReductionPhase.CLOSURE:
            return f"Фаза 2 (замыкание Уоршелла): завершён проход k = {snapshot.k}"
        if snapshot.phase is ReductionPhase.REACH2:
            return f"Фаза 3 (пути длины ≥ 2, Alt = A·C): вычислена строка i = {snapshot.i}"
        return f"Фаза 4 (редукция R = A ∧ ¬Alt): сформирована строка i = {snapshot.i}"

    @action(emits=(start, render_controls, render_status, render_ticks))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.can_continue = False
        ctx.automatic = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.render_ticks](TicksPresentation(0))
        emits[self.render_status](StatusPresentation("Запуск вычисления..."))
        emits[self.start](request)

    @action
    def remember(self, ctx: ViewContext, snapshot: ReductionSnapshot) -> None:
        ctx.snapshot = snapshot
        ctx.can_continue = not ctx.automatic

    @action(emits=(render_matrices, render_graph, render_controls, render_status, render_ticks))
    def show_step(self, ctx: ViewContext, snapshot: ReductionSnapshot, emits: Emits) -> None:
        emits[self.render_matrices](snapshot)
        emits[self.render_graph](snapshot)
        emits[self.render_ticks](TicksPresentation(snapshot.ticks))
        enabled = not ctx.automatic
        emits[self.render_controls](ControlsPresentation(False, enabled, enabled))
        emits[self.render_status](StatusPresentation(self._status_text(snapshot)))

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
        kept = 0
        removed = 0
        if ctx.snapshot is not None:
            n = len(ctx.snapshot.adjacency)
            for r_idx in range(n):
                for c_idx in range(n):
                    if ctx.snapshot.reduction[r_idx][c_idx]:
                        kept += 1
                    elif ctx.snapshot.adjacency[r_idx][c_idx]:
                        removed += 1
        emits[self.render_ticks](ticks)
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.render_status](
            StatusPresentation(
                f"Готово: в редукции оставлено дуг — {kept}, удалено избыточных — {removed}"
            )
        )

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
