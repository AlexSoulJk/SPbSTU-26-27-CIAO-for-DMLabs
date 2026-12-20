"""Controller алгоритма 3.5.1: d := 2d + x[i] по одному разряду за tick."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    ControllerAutomaton,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    AlgorithmPhase,
    CalculationMode,
    StartInput,
    TupleSnapshot,
)


@dataclass
class TupleControllerContext(AutomatonContext):
    """Переменные модели x, n, d, i, xi."""

    bits: tuple[int, ...] = ()
    index: int = 1
    value: int = 0
    previous_value: int | None = None
    current_bit: int | None = None
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE


class TupleNumberController(ControllerAutomaton[TupleControllerContext]):
    """Цикл с предусловием ``while i <= n`` и ровно n + 1 событиями tick."""

    idle = State(initial=True)
    loop = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @required_command(text="передать снимок (x, i, d) объекту View")
    def draw(self, snapshot: TupleSnapshot) -> None: ...

    @required_command(text="запланировать следующий tick")
    def continue_run(self) -> None: ...

    @guard(text="условие цикла i <= n истинно")
    def index_within_input(self, ctx: TupleControllerContext) -> bool:
        return ctx.index <= len(ctx.bits)

    @guard(text="получен итоговый снимок")
    def phase_completed(self, ctx: TupleControllerContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="автоматический режим и вычисление продолжается")
    def automatic_running(self, ctx: TupleControllerContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.RUN_TO_COMPLETION
        )

    @action(text="x := вход; n := |x|; d := 0; i := 1")
    def initialize(self, ctx: TupleControllerContext, request: StartInput) -> None:
        ctx.bits = request.bits
        ctx.index = 1
        ctx.value = 0
        ctx.previous_value = None
        ctx.current_bit = None
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.RUNNING

    @action(emit=continue_run, text="tick после start")
    def schedule_first_tick(self, ctx: TupleControllerContext, emit: Emit) -> None:
        emit()

    @action(text="учесть одну проверку i <= n")
    def count_tick(self, ctx: TupleControllerContext) -> None:
        ctx.tick_count += 1

    @action(text="d := 2d + x[i]; i := i + 1")
    def apply_horner(self, ctx: TupleControllerContext) -> None:
        bit = ctx.bits[ctx.index - 1]
        ctx.previous_value = ctx.value
        ctx.current_bit = bit
        ctx.value = ctx.value * 2 + bit
        ctx.index += 1

    @action(text="зафиксировать завершение вычисления")
    def mark_completed(self, ctx: TupleControllerContext) -> None:
        ctx.phase = AlgorithmPhase.COMPLETED

    @action(text="сбросить d, i и последнее вычисление")
    def reset_progress(self, ctx: TupleControllerContext) -> None:
        ctx.index = 1
        ctx.value = 0
        ctx.previous_value = None
        ctx.current_bit = None
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE

    @action(emit=draw, text="draw(x, d)")
    def publish(self, ctx: TupleControllerContext, emit: Emit) -> None:
        emit(
            TupleSnapshot(
                bits=ctx.bits,
                index=ctx.index,
                value=ctx.value,
                previous_value=ctx.previous_value,
                current_bit=ctx.current_bit,
                tick_count=ctx.tick_count,
                phase=ctx.phase,
                mode=ctx.mode,
            )
        )

    @action(emit=continue_run, text="tick после ret_comp в автоматическом режиме")
    def schedule_next(self, ctx: TupleControllerContext, emit: Emit) -> None:
        emit()

    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, schedule_first_tick),
        target=loop,
    )
    on_loop_body = transition(
        source=loop,
        event=tick,
        guard=index_within_input,
        actions=(count_tick, apply_horner, publish),
        target=wait,
    )
    on_loop_end = transition(
        source=loop,
        event=tick,
        otherwise=True,
        actions=(count_tick, mark_completed, publish),
        target=wait,
    )
    on_ret_completed = transition(
        source=wait,
        event=ret_comp,
        guard=phase_completed,
        target=completed,
    )
    on_ret_automatic = transition(
        source=wait,
        event=ret_comp,
        guard=automatic_running,
        actions=(schedule_next,),
        target=loop,
    )
    on_ret_step = transition(
        source=wait,
        event=ret_comp,
        otherwise=True,
        target=loop,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress,),
        target=idle,
    )
    on_finish = transition(source=completed, event=finish, target=done)


__all__ = ["TupleControllerContext", "TupleNumberController"]
