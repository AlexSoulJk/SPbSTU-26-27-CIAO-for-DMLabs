"""View-автомат лабораторной работы перечисления подмножеств N."""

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
    CountableSetSnapshot,
    DataPresentation,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    Subset,
)


def _format_subset(subset: Subset | None) -> str:
    if subset is None:
        return "—"
    if not subset:
        return "{}"
    return "{" + ", ".join(map(str, subset)) + "}"


@dataclass
class ViewContext(AutomatonContext):
    """Последние данные, полученные от Controller для отрисовки в окне."""

    n: int = 0
    queue: tuple[Subset, ...] = ()
    extracted: Subset | None = None
    current: Subset | None = None
    history: tuple[Subset, ...] = ()
    step_count: int = 0
    n_incremented: bool = False
    phase: SnapshotPhase = SnapshotPhase.IDLE


class CountableSetView(ViewAutomaton[ViewContext]):
    """Связывает события Tkinter Window с Controller и формирует DTO."""

    idle = State(initial=True)
    step_pending = State()
    step_ready = State()
    batch_running = State()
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
    def draw(self, snapshot: CountableSetSnapshot) -> None: ...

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

    @guard(text="выбран пошаговый режим")
    def is_step_mode(self, ctx: ViewContext, request: StartInput) -> bool:
        return request.mode is ExecutionMode.STEP_BY_STEP

    @guard(text="пакетный режим с 0 шагов")
    def is_zero_batch(self, ctx: ViewContext, request: StartInput) -> bool:
        return request.mode is ExecutionMode.RUN_N_STEPS and request.target_steps == 0

    @guard(text="получен итоговый снимок")
    def is_completed_snapshot(
        self,
        ctx: ViewContext,
        snapshot: CountableSetSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def apply_snapshot(
        self,
        ctx: ViewContext,
        snapshot: CountableSetSnapshot,
    ) -> None:
        ctx.n = snapshot.n
        ctx.queue = snapshot.queue
        ctx.extracted = snapshot.extracted
        ctx.current = snapshot.current
        ctx.history = snapshot.history
        ctx.step_count = snapshot.step_count
        ctx.n_incremented = snapshot.n_incremented
        ctx.phase = snapshot.phase

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(
            n=ctx.n,
            queue=ctx.queue,
            extracted=ctx.extracted,
            current=ctx.current,
            history=ctx.history,
            step_count=ctx.step_count,
            n_incremented=ctx.n_incremented,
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
            return "Выберите режим и нажмите «Начать»"
        if ctx.step_count == 0:
            if ctx.phase is SnapshotPhase.COMPLETED:
                return "Готово (0 шагов): сгенерировано начальное множество {}"
            return "Инициализация: n = 0, в очередь добавлено {}, выдано {}"
        extracted_text = _format_subset(ctx.extracted)
        current_text = _format_subset(ctx.current)
        if ctx.phase is SnapshotPhase.COMPLETED:
            return (
                f"Готово: выполнено шагов — {ctx.step_count}, "
                f"всего сгенерировано подмножеств — {len(ctx.history)}"
            )
        if ctx.n_incremented:
            return (
                f"Шаг {ctx.step_count}: извлечено {extracted_text} -> "
                f"n увеличено до {ctx.n}, выдано {current_text}"
            )
        return (
            f"Шаг {ctx.step_count}: извлечено {extracted_text}, "
            f"добавлено n = {ctx.n} -> выдано {current_text}"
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
            self._busy_controls(show_next=request.mode is ExecutionMode.STEP_BY_STEP)
        )
        emits[self.render_status](StatusPresentation("Запуск генератора..."))

    @action(emits=(tick, render_controls, render_status))
    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._busy_controls(show_next=True))
        emits[self.render_status](StatusPresentation("Выполняется шаг алгоритма..."))

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is SnapshotPhase.STEP_READY:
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

    on_step_init = transition(
        source=idle,
        event=init_clicked,
        guard=is_step_mode,
        actions=(publish_start,),
        target=step_pending,
    )
    on_zero_batch_init = transition(
        source=idle,
        event=init_clicked,
        guard=is_zero_batch,
        actions=(publish_start,),
        target=step_pending,
    )
    on_batch_init = transition(
        source=idle,
        event=init_clicked,
        otherwise=True,
        actions=(publish_start,),
        target=batch_running,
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
    on_step_draw_ready = transition(
        source=step_pending,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_snapshot),
        target=step_ready,
    )
    on_batch_draw = transition(
        source=batch_running,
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


__all__ = ["CountableSetView", "ViewContext"]