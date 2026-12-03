"""View алгоритма Уоршалла: показывает снимки Controller и ведёт режим вычисления.

Управление потоком по нотации отчёта: Controller после ``draw`` ждёт в
состоянии ``wait`` команду ``ret_comp``. View отправляет её только тогда,
когда нужно следующее вычисление: по кнопке «Шаг» (режим «Пошагово») или
сразу же после каждого снимка (режим «До конца»). Режим приходит вместе с
``StartInput`` при нажатии «Загрузить».
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    DataPresentation,
    StartInput,
    StatusPresentation,
    StepKind,
    WarshallSnapshot,
)


@dataclass
class ViewContext(AutomatonContext):
    """Показанные данные: исходное отношение, история снимков и режим."""

    relation: tuple[tuple[int, ...], ...] = ()
    history: list[WarshallSnapshot] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    total: int = 0


class WarshallView(ViewAutomaton[ViewContext]):
    """Маршрутизирует намерения Window и формирует presentation-DTO."""

    idle = State(initial=True)
    running = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: WarshallSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="получен снимок FINISH")
    def finish_snapshot(self, ctx: ViewContext, snapshot: WarshallSnapshot) -> bool:
        return snapshot.kind is StepKind.FINISH

    @guard(text="режим «До конца» и это не FINISH")
    def run_snapshot(self, ctx: ViewContext, snapshot: WarshallSnapshot) -> bool:
        return (
            ctx.mode is CalculationMode.RUN_TO_COMPLETION
            and snapshot.kind is not StepKind.FINISH
        )

    @action(text="запомнить отношение и режим, история := [INIT]")
    def remember_start(self, ctx: ViewContext, request: StartInput) -> None:
        size = len(request.relation)
        ctx.relation = request.relation
        ctx.history = [WarshallSnapshot(request.relation, 0, 0, 0, StepKind.INIT)]
        ctx.mode = request.mode
        ctx.total = size**3 + 2

    @action(text="добавить снимок в историю")
    def record_snapshot(self, ctx: ViewContext, snapshot: WarshallSnapshot) -> None:
        ctx.history.append(snapshot)

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        snap = ctx.history[-1]
        return DataPresentation(
            ctx.relation, snap.matrix, snap.kind, snap.i, snap.j, snap.k
        )

    @staticmethod
    def _status(ctx: ViewContext) -> StatusPresentation:
        snap = ctx.history[-1]
        if snap.kind in (StepKind.INIT, StepKind.FINISH):
            indexes = "—"
        else:
            indexes = f"i = {snap.i}, j = {snap.j}, k = {snap.k}"
        return StatusPresentation(
            f"Шаг {len(ctx.history)} из {ctx.total}   |   {indexes}"
        )

    @staticmethod
    def _busy_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=False, next_enabled=False, inputs_enabled=False
        )

    @staticmethod
    def _ready_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=True, next_enabled=True, inputs_enabled=False
        )

    @staticmethod
    def _completed_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=True, next_enabled=False, inputs_enabled=True
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self, ctx: ViewContext, request: StartInput, emits: Emits
    ) -> None:
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(reset, start, render_data, render_controls, render_status))
    def publish_restart(
        self, ctx: ViewContext, request: StartInput, emits: Emits
    ) -> None:
        emits[self.reset]()
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(ret_comp, render_controls))
    def publish_continue(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        emits[self.render_controls](self._busy_controls(ctx))

    @action(emits=(ret_comp,))
    def publish_resume(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_ready_view(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._ready_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(render_data, render_controls, render_status))
    def publish_completed_view(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._completed_controls(ctx))
        emits[self.render_status](self._status(ctx))

    on_idle_init = transition(
        source=idle,
        event=init_clicked,
        actions=(remember_start, publish_start),
        target=running,
    )

    on_draw_finish = transition(
        source=running,
        event=draw,
        guard=finish_snapshot,
        actions=(record_snapshot, publish_completed_view),
        target=completed,
    )
    on_draw_run = transition(
        source=running,
        event=draw,
        guard=run_snapshot,
        actions=(record_snapshot, publish_resume),
        target=running,
    )
    on_draw_show = transition(
        source=running,
        event=draw,
        otherwise=True,
        actions=(record_snapshot, publish_ready_view),
        target=ready,
    )
    on_running_next = transition(source=running, event=next_clicked, target=running)
    on_running_init = transition(source=running, event=init_clicked, target=running)

    on_ready_next = transition(
        source=ready,
        event=next_clicked,
        actions=(publish_continue,),
        target=running,
    )
    on_ready_init = transition(
        source=ready,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )

    on_done_next = transition(source=completed, event=next_clicked, target=completed)
    on_done_init = transition(
        source=completed,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )


__all__ = ["ViewContext", "WarshallView"]
