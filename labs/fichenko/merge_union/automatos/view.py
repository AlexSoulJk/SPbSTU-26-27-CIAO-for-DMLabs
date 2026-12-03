"""View слияния (объединение): показывает снимки Controller и ведёт режим вычисления.

Управление потоком по нотации отчёта: Controller после ``draw`` ждёт в
состоянии ``wait`` (или ``wait2``) команду ``ret_comp``. View отправляет её
только тогда, когда нужно следующее вычисление: по кнопке «Шаг» (режим
«Пошагово») или сразу же после каждого снимка (режим «До конца»). Режим
приходит вместе с ``StartInput`` при нажатии «Загрузить».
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
    MergeSnapshot,
    StartInput,
    StatusPresentation,
    StepKind,
)


@dataclass
class ViewContext(AutomatonContext):
    """Показанные данные: история снимков, режим и ожидаемое число снимков."""

    history: list[MergeSnapshot] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    total: int = 0


def _caption(snap: MergeSnapshot) -> str:
    """Пояснение шага (caption(act) из отчёта)."""

    kind = snap.act
    if kind is StepKind.INIT:
        return "Начало: C пуст, pa = 1, pb = 1"
    if kind is StepKind.END:
        return "Готово: C = A ∪ B"
    i, j = snap.pa - 1, snap.pb - 1
    added = snap.c[-1]
    if kind is StepKind.FROM_A:
        other = snap.b[snap.pb - 1]
        return f"A[{i}] = {added} < B[{snap.pb}] = {other}: элемент из A добавлен в C"
    if kind is StepKind.FROM_B:
        other = snap.a[snap.pa - 1]
        return f"A[{snap.pa}] = {other} > B[{j}] = {added}: элемент из B добавлен в C"
    if kind is StepKind.BOTH:
        return f"A[{i}] = B[{j}] = {added}: общий элемент добавлен один раз"
    if kind is StepKind.TAIL_A:
        return f"A[{i}] = {added}: дописан остаток A"
    return f"B[{j}] = {added}: дописан остаток B"


class MergeView(ViewAutomaton[ViewContext]):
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
    def draw(self, snapshot: MergeSnapshot) -> None: ...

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

    @guard(text="получен снимок END")
    def end_snapshot(self, ctx: ViewContext, snapshot: MergeSnapshot) -> bool:
        return snapshot.act is StepKind.END

    @guard(text="режим «До конца» и это не END")
    def run_snapshot(self, ctx: ViewContext, snapshot: MergeSnapshot) -> bool:
        return (
            ctx.mode is CalculationMode.RUN_TO_COMPLETION
            and snapshot.act is not StepKind.END
        )

    @action(text="запомнить режим, история := [INIT]")
    def remember_start(self, ctx: ViewContext, request: StartInput) -> None:
        ctx.history = [
            MergeSnapshot(request.a, request.b, (), 1, 1, 0, StepKind.INIT)
        ]
        ctx.mode = request.mode
        ctx.total = len(set(request.a) | set(request.b)) + 2

    @action(text="добавить снимок в историю")
    def record_snapshot(self, ctx: ViewContext, snapshot: MergeSnapshot) -> None:
        ctx.history.append(snapshot)

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        snap = ctx.history[-1]
        return DataPresentation(
            snap.a, snap.b, snap.c, snap.pa, snap.pb, snap.q, snap.act
        )

    @staticmethod
    def _status(ctx: ViewContext) -> StatusPresentation:
        snap = ctx.history[-1]
        return StatusPresentation(
            f"Шаг {len(ctx.history)} из {ctx.total}   |   {_caption(snap)}"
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

    on_draw_end = transition(
        source=running,
        event=draw,
        guard=end_snapshot,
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


__all__ = ["MergeView", "ViewContext"]
