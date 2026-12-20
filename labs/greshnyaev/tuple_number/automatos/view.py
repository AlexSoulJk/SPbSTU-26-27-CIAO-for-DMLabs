"""View алгоритма 3.5.1: показать кортеж и d, затем вернуть ret_comp."""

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
    AlgorithmPhase,
    CalculationMode,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    TupleDataPresentation,
    TupleSnapshot,
    busy_controls,
    busy_step_controls,
    completed_controls,
    final_controls,
    idle_controls,
    running_step_controls,
)


@dataclass
class TupleViewContext(AutomatonContext):
    """Последний снимок x, d и число уже обработанных разрядов."""

    bits: tuple[int, ...] = ()
    processed: int = 0
    value: int = 0
    previous_value: int | None = None
    current_bit: int | None = None
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE


class TupleNumberView(ViewAutomaton[TupleViewContext]):
    """Маршрутизирует намерения Window и публикует представления."""

    idle = State(initial=True)
    wait = State()
    show = State()
    completed = State()
    final = State(final=True)

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command(external=True)
    def finish_clicked(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TupleSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(text="передать Controller следующий tick")
    def step(self) -> None: ...

    @required_command(text="внутренний tick View")
    def continue_view(self) -> None: ...

    @required_command(text="вернуть управление Controller")
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: TupleDataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="получен итоговый снимок")
    def snapshot_completed(self, ctx: TupleViewContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="пошаговый режим и вычисление ещё идёт")
    def next_allowed(self, ctx: TupleViewContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.STEP_BY_STEP
        )

    @action
    def remember_start(self, ctx: TupleViewContext, request: StartInput) -> None:
        ctx.bits = request.bits
        ctx.processed = 0
        ctx.value = 0
        ctx.previous_value = None
        ctx.current_bit = None
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: TupleViewContext,
        snapshot: TupleSnapshot,
    ) -> None:
        ctx.bits = snapshot.bits
        ctx.processed = min(max(snapshot.index - 1, 0), len(snapshot.bits))
        ctx.value = snapshot.value
        ctx.previous_value = snapshot.previous_value
        ctx.current_bit = snapshot.current_bit
        ctx.tick_count = snapshot.tick_count
        ctx.mode = snapshot.mode
        ctx.phase = snapshot.phase

    @action
    def reset_context(self, ctx: TupleViewContext) -> None:
        ctx.processed = 0
        ctx.value = 0
        ctx.previous_value = None
        ctx.current_bit = None
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE

    @staticmethod
    def _data(ctx: TupleViewContext) -> TupleDataPresentation:
        return TupleDataPresentation(
            bits=ctx.bits,
            processed=ctx.processed,
            value=ctx.value,
            previous_value=ctx.previous_value,
            current_bit=ctx.current_bit,
            tick_count=ctx.tick_count,
            phase=ctx.phase,
            mode=ctx.mode,
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.start](StartInput(ctx.bits, ctx.mode))
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](busy_controls())
        emits[self.render_status](
            StatusPresentation("Запуск: Controller проверяет условие i ≤ n…")
        )

    @action(emits=(render_data, render_status, continue_view))
    def show_snapshot(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is AlgorithmPhase.COMPLETED:
            text = (
                f"Цикл завершён: i = {ctx.processed + 1} = n + 1, "
                f"d = {ctx.value}"
            )
        elif ctx.current_bit is not None:
            text = (
                f"d := 2·{ctx.previous_value} + {ctx.current_bit} = {ctx.value}; "
                f"обработано {ctx.processed} из {len(ctx.bits)}"
            )
        else:
            text = "show_result: исходные данные получены"
        emits[self.render_status](StatusPresentation(text))
        emits[self.continue_view]()

    @action(emits=(ret_comp, render_controls, render_status))
    def finish_display(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        if ctx.phase is AlgorithmPhase.COMPLETED:
            code = "".join(str(bit) for bit in ctx.bits)
            emits[self.render_controls](completed_controls())
            emits[self.render_status](
                StatusPresentation(
                    f"Готово: ({code})₂ = {ctx.value} · "
                    f"tick Controller: {ctx.tick_count}"
                )
            )
        elif ctx.mode is CalculationMode.STEP_BY_STEP:
            emits[self.render_controls](running_step_controls())
            emits[self.render_status](
                StatusPresentation("Шаг выполнен. Нажмите «Следующий шаг».")
            )
        else:
            emits[self.render_controls](busy_controls())
            emits[self.render_status](
                StatusPresentation("Автоматический режим: вычисление продолжается…")
            )

    @action(emits=(step, render_controls, render_status))
    def request_next(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.step]()
        emits[self.render_controls](busy_step_controls())
        emits[self.render_status](
            StatusPresentation("Передаём Controller следующий tick…")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_reset(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](idle_controls())
        emits[self.render_status](
            StatusPresentation("Прогресс сброшен. Можно изменить кортеж и запустить снова.")
        )

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: TupleViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](final_controls())
        emits[self.render_status](StatusPresentation("Работа завершена."))

    on_start = transition(
        source=idle,
        event=start_clicked,
        actions=(remember_start, publish_start),
        target=wait,
    )
    on_draw = transition(
        source=wait,
        event=draw,
        actions=(apply_snapshot, show_snapshot),
        target=show,
    )
    on_completed_shown = transition(
        source=show,
        event=tick,
        guard=snapshot_completed,
        actions=(finish_display,),
        target=completed,
    )
    on_running_shown = transition(
        source=show,
        event=tick,
        otherwise=True,
        actions=(finish_display,),
        target=wait,
    )
    on_next = transition(
        source=wait,
        event=next_clicked,
        guard=next_allowed,
        actions=(request_next,),
        target=wait,
    )
    on_next_ignored = transition(
        source=wait,
        event=next_clicked,
        otherwise=True,
        target=wait,
    )
    on_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(reset_context, publish_reset),
        target=idle,
    )
    on_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["TupleNumberView", "TupleViewContext"]
