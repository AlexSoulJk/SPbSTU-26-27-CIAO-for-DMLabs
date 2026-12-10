"""View-автомат лабораторной работы: Решето Эратосфена."""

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
    ControlsPresentation,
    DataPresentation,
    EratosthenesSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepRecord,
)


def _format_crossed(values: tuple[int, ...], limit: int = 8) -> str:
    if not values:
        return "нет новых"
    if len(values) <= limit:
        return ", ".join(map(str, values))
    head = ", ".join(map(str, values[:limit]))
    return f"{head} ... (всего {len(values)})"


@dataclass
class ViewContext(AutomatonContext):
    """Последние доменные данные от Controller для отрисовки в окне."""

    n: int = 0
    remaining: tuple[int, ...] = ()
    primes: tuple[int, ...] = ()
    crossed: tuple[int, ...] = ()
    current_x: int | None = None
    last_y: int | None = None
    last_crossed: tuple[int, ...] = ()
    step_count: int = 0
    outer_ticks: int = 0
    inner_ticks: int = 0
    tick_count: int = 0
    history: tuple[StepRecord, ...] = ()
    phase: SnapshotPhase = SnapshotPhase.IDLE


class EratosthenesView(ViewAutomaton[ViewContext]):
    """Связывает события Tkinter Window с EratosthenesController и формирует DTO."""

    idle = State(initial=True)
    step_pending = State()
    step_ready = State()
    auto_running = State()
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
    def draw(self, snapshot: EratosthenesSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="n < 2 сразу на входе")
    def is_empty_range(self, ctx: ViewContext, request: StartInput) -> bool:
        return request.n < 2

    @guard(text="выбран пошаговый режим и n >= 2")
    def is_step_mode(self, ctx: ViewContext, request: StartInput) -> bool:
        return request.n >= 2 and request.mode is ExecutionMode.STEP_BY_STEP

    @guard(text="получен итоговый снимок")
    def is_completed_snapshot(
        self,
        ctx: ViewContext,
        snapshot: EratosthenesSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def apply_snapshot(
        self,
        ctx: ViewContext,
        snapshot: EratosthenesSnapshot,
    ) -> None:
        ctx.n = snapshot.n
        ctx.remaining = snapshot.remaining
        ctx.primes = snapshot.primes
        ctx.crossed = snapshot.crossed
        ctx.current_x = snapshot.current_x
        ctx.last_y = snapshot.last_y
        ctx.last_crossed = snapshot.last_crossed
        ctx.step_count = snapshot.step_count
        ctx.outer_ticks = snapshot.outer_ticks
        ctx.inner_ticks = snapshot.inner_ticks
        ctx.tick_count = snapshot.tick_count
        ctx.history = snapshot.history
        ctx.phase = snapshot.phase

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(
            n=ctx.n,
            remaining=ctx.remaining,
            primes=ctx.primes,
            crossed=ctx.crossed,
            current_x=ctx.current_x,
            last_y=ctx.last_y,
            last_crossed=ctx.last_crossed,
            step_count=ctx.step_count,
            outer_ticks=ctx.outer_ticks,
            inner_ticks=ctx.inner_ticks,
            tick_count=ctx.tick_count,
            history=ctx.history,
            completed=ctx.phase is SnapshotPhase.COMPLETED,
        )

    @staticmethod
    def _idle_controls() -> ControlsPresentation:
        return ControlsPresentation(
            show_init=True,
            inputs_enabled=True,
            show_next=False,
            next_enabled=False,
            show_reset=False,
            reset_enabled=False,
            show_finish=False,
            finish_enabled=False,
        )

    @staticmethod
    def _busy_controls(*, show_next: bool) -> ControlsPresentation:
        return ControlsPresentation(
            show_init=False,
            inputs_enabled=False,
            show_next=show_next,
            next_enabled=False,
            show_reset=show_next,
            reset_enabled=False,
            show_finish=show_next,
            finish_enabled=False,
        )

    @staticmethod
    def _step_ready_controls() -> ControlsPresentation:
        return ControlsPresentation(
            show_init=False,
            inputs_enabled=False,
            show_next=True,
            next_enabled=True,
            show_reset=True,
            reset_enabled=True,
            show_finish=True,
            finish_enabled=True,
        )

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        return ControlsPresentation(
            show_init=False,
            inputs_enabled=False,
            show_next=False,
            next_enabled=False,
            show_reset=True,
            reset_enabled=True,
            show_finish=True,
            finish_enabled=True,
        )

    @staticmethod
    def _status_text(ctx: ViewContext) -> str:
        if ctx.phase is SnapshotPhase.IDLE:
            return "Введите натуральное число n > 1, выберите режим и нажмите «Начать»"
        if ctx.phase is SnapshotPhase.COMPLETED:
            return (
                f"Готово: найдено простых чисел <= {ctx.n} — {len(ctx.primes)} "
                f"(проверок tick = {ctx.tick_count}: внешн. {ctx.outer_ticks}, "
                f"внутр. {ctx.inner_ticks})"
            )
        if ctx.step_count == 0:
            return f"Инициализация: B = {{2..{ctx.n}}}. Нажмите «Следующий шаг»"
        crossed_text = _format_crossed(ctx.last_crossed)
        return (
            f"Шаг {ctx.step_count}: простое x = {ctx.current_x}, "
            f"вычеркнуто кратных: {crossed_text} (осталось в B: {len(ctx.remaining)})"
        )

    @action(emits=(start, render_controls, render_status))
    def publish_start(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.start](request)
        emits[self.render_controls](
            self._busy_controls(
                show_next=request.n >= 2
                and request.mode is ExecutionMode.STEP_BY_STEP
            )
        )
        emits[self.render_status](StatusPresentation("Запуск Решета Эратосфена..."))

    @action(emits=(tick, render_controls, render_status))
    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._busy_controls(show_next=True))
        emits[self.render_status](StatusPresentation("Поиск простого числа и вычёркивание..."))

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is SnapshotPhase.RUNNING:
            controls = self._step_ready_controls()
        elif ctx.phase is SnapshotPhase.COMPLETED:
            controls = self._completed_controls()
        else:
            controls = self._idle_controls()
        emits[self.render_controls](controls)
        emits[self.render_status](StatusPresentation(self._status_text(ctx)))
        emits[self.ret_comp]()

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](self._busy_controls(show_next=False))
        emits[self.render_status](StatusPresentation("Выполняется сброс..."))

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](self._busy_controls(show_next=False))
        emits[self.render_status](StatusPresentation("Работа завершена"))

    on_empty_init = transition(
        source=idle,
        event=init_clicked,
        guard=is_empty_range,
        actions=(publish_start,),
        target=step_pending,
    )
    on_step_init = transition(
        source=idle,
        event=init_clicked,
        guard=is_step_mode,
        actions=(publish_start,),
        target=step_pending,
    )
    on_auto_init = transition(
        source=idle,
        event=init_clicked,
        otherwise=True,
        actions=(publish_start,),
        target=auto_running,
    )

    on_next = transition(
        source=step_ready,
        event=next_clicked,
        actions=(publish_next,),
        target=step_pending,
    )

    on_step_draw_completed = transition(
        source=step_pending,
        event=draw,
        guard=is_completed_snapshot,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )
    on_step_draw_running = transition(
        source=step_pending,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_snapshot),
        target=step_ready,
    )
    on_auto_draw = transition(
        source=auto_running,
        event=draw,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )

    on_step_reset = transition(
        source=step_ready,
        event=reset_clicked,
        actions=(publish_reset,),
        target=reset_pending,
    )
    on_completed_reset = transition(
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

    on_step_finish = transition(
        source=step_ready,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )
    on_completed_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["EratosthenesView", "ViewContext"]