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
    CompareStep,
    ControlsPresentation,
    DataPresentation,
    SearchSnapshot,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    needs_compare,
)


@dataclass
class ViewContext(AutomatonContext):

    rows: tuple[tuple[int, ...], ...] = ()
    x: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    steps: tuple[CompareStep, ...] = ()
    result: int | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class BfCalcView(ViewAutomaton[ViewContext]):

    idle = State(initial=True)
    step_ready = State()
    step_pending = State()
    continuous_running = State()
    completed = State()
    reset_pending = State()
    final = State(final=True)

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command(external=True)
    def finish_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: SearchSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command
    def draw_completed(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="выбран пошаговый режим")
    def step_mode(self, ctx: ViewContext, request: StartInput) -> bool:
        return needs_compare(request) and request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="k = 0 или n = 0")
    def empty_request(self, ctx: ViewContext, request: StartInput) -> bool:
        return not needs_compare(request)

    @guard(text="получен итоговый снимок")
    def completed_snapshot(self, ctx: ViewContext, snapshot: SearchSnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def remember_start(self, ctx: ViewContext, request: StartInput) -> None:
        ctx.rows = request.rows
        ctx.x = request.x
        ctx.mode = request.mode
        ctx.steps = ()
        ctx.result = None
        ctx.phase = SnapshotPhase.IDLE

    @action
    def apply_snapshot(self, ctx: ViewContext, snapshot: SearchSnapshot) -> None:
        ctx.rows = snapshot.rows
        ctx.x = snapshot.x
        ctx.steps = snapshot.steps
        ctx.result = snapshot.result
        ctx.phase = snapshot.phase

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(ctx.rows, ctx.x, ctx.steps, ctx.result)

    @staticmethod
    def _idle_controls() -> ControlsPresentation:
        return ControlsPresentation(True, True, False, False, False, False)

    @staticmethod
    def _step_controls(*, enabled: bool) -> ControlsPresentation:
        return ControlsPresentation(False, False, True, enabled, False, False)

    @staticmethod
    def _running_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, False, False)

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, True, True)

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        controls = self._running_controls()
        if needs_compare(request) and request.mode is CalculationMode.STEP_BY_STEP:
            controls = self._step_controls(enabled=True)
        emits[self.render_controls](controls)
        emits[self.render_status](StatusPresentation("Поиск запущен"))

    @action(emits=(tick, render_controls, render_status))
    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется одно сравнение"))

    @action(emits=(render_data, render_controls, render_status, draw_completed))
    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is SnapshotPhase.RUNNING:
            controls = self._step_controls(enabled=True)
            status = "Можно выполнить следующее сравнение"
        elif ctx.phase is SnapshotPhase.COMPLETED:
            controls = self._completed_controls()
            if ctx.result == 1 and ctx.steps:
                status = (
                    f"Готово: x совпадает со строкой {ctx.steps[-1].row}, "
                    "результат 1"
                )
            elif ctx.result == 1:
                status = "Готово: результат 1"
            else:
                status = "Готово: совпадающей строки нет, результат 0"
        else:
            controls = self._idle_controls()
            status = "Введите матрицу f, вектор x и выберите режим"
        emits[self.render_controls](controls)
        emits[self.render_status](StatusPresentation(status))
        emits[self.draw_completed]()

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Выполняется сброс"))

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Работа завершена"))

    on_empty_init = transition(
        source=idle,
        event=init_clicked,
        guard=empty_request,
        actions=(remember_start, publish_start),
        target=step_pending,
    )
    on_step_init = transition(
        source=idle,
        event=init_clicked,
        guard=step_mode,
        actions=(remember_start, publish_start),
        target=step_ready,
    )
    on_automatic_init = transition(
        source=idle,
        event=init_clicked,
        otherwise=True,
        actions=(remember_start, publish_start),
        target=continuous_running,
    )
    on_next = transition(
        source=step_ready,
        event=next_clicked,
        actions=(publish_next,),
        target=step_pending,
    )
    on_completed_step_draw = transition(
        source=step_pending,
        event=draw,
        guard=completed_snapshot,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )
    on_running_step_draw = transition(
        source=step_pending,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_snapshot),
        target=step_ready,
    )
    on_automatic_draw = transition(
        source=continuous_running,
        event=draw,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )
    on_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(publish_reset,),
        target=reset_pending,
    )
    on_reset_draw = transition(
        source=reset_pending,
        event=draw,
        actions=(apply_snapshot, publish_snapshot),
        target=idle,
    )
    on_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["BfCalcView", "ViewContext"]