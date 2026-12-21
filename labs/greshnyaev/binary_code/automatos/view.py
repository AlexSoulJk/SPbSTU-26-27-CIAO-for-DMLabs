"""View алгоритма 1.3.2: show_digit, show_result и ret_comp."""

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
    BinaryDataPresentation,
    BinarySnapshot,
    CalculationMode,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    ViewStage,
    binary_from_lsb_bits,
    busy_controls,
    busy_step_controls,
    completed_controls,
    final_controls,
    idle_controls,
    running_step_controls,
)


@dataclass
class BinaryViewContext(AutomatonContext):
    """Данные последнего снимка и этап его показа."""

    original: int = 0
    number: int = 0
    bits: tuple[int, ...] = ()
    index: int = 0
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE
    stage: ViewStage = ViewStage.INITIAL


class BinaryCodeView(ViewAutomaton[BinaryViewContext]):
    """Маршрутизирует намерения пользователя и публикует DTO представления."""

    idle = State(initial=True)
    wait = State()
    s_digit = State()
    s_result = State()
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
    def draw(self, snapshot: BinarySnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(text="передать Controller следующий tick")
    def step(self) -> None: ...

    @required_command(text="внутренний tick View для перехода между этапами показа")
    def continue_view(self) -> None: ...

    @required_command(text="вернуть управление Controller")
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: BinaryDataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="получен итоговый снимок")
    def snapshot_completed(self, ctx: BinaryViewContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="пошаговый режим и вычисление ещё идёт")
    def next_allowed(self, ctx: BinaryViewContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.STEP_BY_STEP
        )

    @action
    def remember_start(self, ctx: BinaryViewContext, request: StartInput) -> None:
        ctx.original = request.number
        ctx.number = request.number
        ctx.bits = ()
        ctx.index = 0
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.IDLE
        ctx.stage = ViewStage.INITIAL

    @action
    def apply_snapshot(
        self,
        ctx: BinaryViewContext,
        snapshot: BinarySnapshot,
    ) -> None:
        ctx.original = snapshot.original
        ctx.number = snapshot.number
        ctx.bits = snapshot.bits
        ctx.index = snapshot.index
        ctx.tick_count = snapshot.tick_count
        ctx.mode = snapshot.mode
        ctx.phase = snapshot.phase

    @action
    def reset_context(self, ctx: BinaryViewContext) -> None:
        ctx.number = ctx.original
        ctx.bits = ()
        ctx.index = 0
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE
        ctx.stage = ViewStage.INITIAL

    @staticmethod
    def _data(ctx: BinaryViewContext) -> BinaryDataPresentation:
        return BinaryDataPresentation(
            original=ctx.original,
            number=ctx.number,
            bits=ctx.bits,
            binary=(
                binary_from_lsb_bits(ctx.bits)
                if ctx.stage is ViewStage.RESULT
                else None
            ),
            stage=ctx.stage,
            index=ctx.index,
            tick_count=ctx.tick_count,
            phase=ctx.phase,
            mode=ctx.mode,
        )

    @staticmethod
    def _running_controls(ctx: BinaryViewContext) -> ControlsPresentation:
        if ctx.mode is CalculationMode.STEP_BY_STEP:
            return running_step_controls()
        return busy_controls()

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self,
        ctx: BinaryViewContext,
        emits: Emits,
    ) -> None:
        emits[self.start](StartInput(ctx.original, ctx.mode))
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](busy_controls())
        emits[self.render_status](
            StatusPresentation("Запуск: Controller выполняет первую проверку…")
        )

    @action(emits=(render_data, render_status, continue_view))
    def show_digit(self, ctx: BinaryViewContext, emits: Emits) -> None:
        ctx.stage = ViewStage.DIGIT
        emits[self.render_data](self._data(ctx))
        if ctx.bits:
            bit = ctx.bits[-1]
            previous_number = ctx.number * 2 + bit
            status = (
                f"show_digit: {previous_number} mod 2 = {bit}; "
                f"N = {previous_number} div 2 = {ctx.number}"
            )
        else:
            status = "show_digit: N = 0 — новых битов нет"
        emits[self.render_status](StatusPresentation(status))
        emits[self.continue_view]()

    @action(emits=(render_data, render_status, continue_view))
    def show_result(self, ctx: BinaryViewContext, emits: Emits) -> None:
        ctx.stage = ViewStage.RESULT
        emits[self.render_data](self._data(ctx))
        emits[self.render_status](
            StatusPresentation(
                f"show_result: накоплено битов {len(ctx.bits)}, "
                f"код {binary_from_lsb_bits(ctx.bits)}₂"
            )
        )
        emits[self.continue_view]()

    @action(emits=(ret_comp, render_controls, render_status))
    def finish_display(self, ctx: BinaryViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        if ctx.phase is AlgorithmPhase.COMPLETED:
            emits[self.render_controls](completed_controls())
            emits[self.render_status](
                StatusPresentation(
                    f"Готово: {ctx.original} = {binary_from_lsb_bits(ctx.bits)}₂ · "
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
    def request_next(self, ctx: BinaryViewContext, emits: Emits) -> None:
        emits[self.step]()
        emits[self.render_controls](busy_step_controls())
        emits[self.render_status](
            StatusPresentation("Передаём Controller следующий tick…")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_reset(self, ctx: BinaryViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](idle_controls())
        emits[self.render_status](
            StatusPresentation("Прогресс сброшен. Можно изменить N и запустить снова.")
        )

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: BinaryViewContext, emits: Emits) -> None:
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
        actions=(apply_snapshot, show_digit),
        target=s_digit,
    )
    on_digit_shown = transition(
        source=s_digit,
        event=tick,
        actions=(show_result,),
        target=s_result,
    )
    on_completed_result = transition(
        source=s_result,
        event=tick,
        guard=snapshot_completed,
        actions=(finish_display,),
        target=completed,
    )
    on_running_result = transition(
        source=s_result,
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


__all__ = ["BinaryCodeView", "BinaryViewContext"]
