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
    StirlingPhase,
    StirlingSnapshot,
    TicksPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: StirlingSnapshot | None = None
    can_continue: bool = False
    automatic: bool = False


class StirlingView(ViewAutomaton[ViewContext]):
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
    def draw(self, snapshot: StirlingSnapshot) -> None: ...

    @provided_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_array(self, snapshot: StirlingSnapshot) -> None: ...

    @required_command(external=True)
    def render_info(self, snapshot: StirlingSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @required_command(external=True)
    def render_ticks(self, ticks: TicksPresentation) -> None: ...

    @guard
    def auto_or_final(self, ctx: ViewContext, snapshot: StirlingSnapshot) -> bool:
        return ctx.automatic or snapshot.phase is StirlingPhase.FINISH

    @staticmethod
    def _status_text(snapshot: StirlingSnapshot) -> str:
        if snapshot.phase is StirlingPhase.INIT:
            return f"Инициализация рабочего массива: D[{snapshot.j}] = 1"
        if snapshot.phase is StirlingPhase.UPDATE:
            if snapshot.d == snapshot.n:
                formula = f"D[{snapshot.j}] = D[{snapshot.j - 1}] + {snapshot.j}·D[{snapshot.j}]"
            else:
                formula = f"D[{snapshot.j}] = D[{snapshot.j}] + {snapshot.i}·D[{snapshot.j - 1}]"
            return f"Проход i = {snapshot.i}, шаг j = {snapshot.j}: {formula} = {snapshot.values[snapshot.j - 1]}"
        if snapshot.phase is StirlingPhase.OUTER:
            return f"Завершён внешний проход i = {snapshot.i - 1}"
        return f"Вычисление завершено: S({snapshot.m}, {snapshot.n}) = {snapshot.result}"

    @action(emits=(start, render_controls, render_status, render_ticks))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.can_continue = False
        ctx.automatic = False
        emits[self.render_controls](ControlsPresentation(False, False, False))
        emits[self.render_ticks](TicksPresentation(0))
        emits[self.render_status](StatusPresentation("Запуск вычисления..."))
        emits[self.start](request)

    @action
    def remember(self, ctx: ViewContext, snapshot: StirlingSnapshot) -> None:
        ctx.snapshot = snapshot
        ctx.can_continue = snapshot.phase is not StirlingPhase.FINISH and not ctx.automatic

    @action(emits=(render_array, render_info, render_controls, render_status, render_ticks))
    def show_snapshot(self, ctx: ViewContext, snapshot: StirlingSnapshot, emits: Emits) -> None:
        emits[self.render_array](snapshot)
        emits[self.render_info](snapshot)
        emits[self.render_ticks](TicksPresentation(snapshot.ticks))
        enabled = snapshot.phase is not StirlingPhase.FINISH and not ctx.automatic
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

    @action(emits=(render_controls, render_ticks))
    def finish_view(self, ctx: ViewContext, ticks: TicksPresentation, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_ticks](ticks)
        emits[self.render_controls](ControlsPresentation(False, False, False))

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    on_auto_draw = transition(
        source=pending,
        event=draw,
        guard=auto_or_final,
        actions=(remember, show_snapshot, resume),
        target=pending,
    )
    on_step_draw = transition(
        source=pending,
        event=draw,
        otherwise=True,
        actions=(remember, show_snapshot),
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
