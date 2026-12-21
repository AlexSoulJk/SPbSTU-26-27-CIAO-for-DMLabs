"""Controller алгоритма 1.3.2: деление N на 2 и накопление остатков."""

from __future__ import annotations

from dataclasses import dataclass, field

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
    BinarySnapshot,
    CalculationMode,
    StartInput,
)


@dataclass
class BinaryControllerContext(AutomatonContext):
    """Переменные модели N, bits, idx из описания алгоритма."""

    original: int = 0
    number: int = 0
    bits: list[int] = field(default_factory=list)
    index: int = 0
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE


class BinaryCodeController(ControllerAutomaton[BinaryControllerContext]):
    """Реализует ``while N > 0`` с проверкой условия ровно на каждом tick."""

    idle = State(initial=True)
    check = State()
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

    @required_command(text="передать снимок (N, bits) объекту View")
    def draw(self, snapshot: BinarySnapshot) -> None: ...

    @required_command(text="запланировать следующий tick")
    def continue_run(self) -> None: ...

    @guard(text="условие цикла N > 0 истинно")
    def number_is_positive(self, ctx: BinaryControllerContext) -> bool:
        return ctx.number > 0

    @guard(text="получен итоговый снимок")
    def phase_completed(self, ctx: BinaryControllerContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="автоматический режим и вычисление продолжается")
    def automatic_running(self, ctx: BinaryControllerContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.RUN_TO_COMPLETION
        )

    @action(text="N — исходное число; bits := []; idx := 0")
    def initialize(self, ctx: BinaryControllerContext, request: StartInput) -> None:
        ctx.original = request.number
        ctx.number = request.number
        ctx.bits = []
        ctx.index = 0
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.RUNNING

    @action(emit=continue_run, text="tick после start")
    def schedule_first_tick(self, ctx: BinaryControllerContext, emit: Emit) -> None:
        emit()

    @action(text="учесть одну проверку условия цикла")
    def count_tick(self, ctx: BinaryControllerContext) -> None:
        ctx.tick_count += 1

    @action(text="bits[idx] := N mod 2; N := N div 2; idx := idx + 1")
    def extract_bit(self, ctx: BinaryControllerContext) -> None:
        ctx.bits.append(ctx.number % 2)
        ctx.number //= 2
        ctx.index += 1

    @action(text="зафиксировать завершение вычисления")
    def mark_completed(self, ctx: BinaryControllerContext) -> None:
        ctx.phase = AlgorithmPhase.COMPLETED

    @action(text="сбросить прогресс, сохранив исходное N")
    def reset_progress(self, ctx: BinaryControllerContext) -> None:
        ctx.number = ctx.original
        ctx.bits = []
        ctx.index = 0
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE

    @action(emit=draw, text="draw(N, bits)")
    def publish(self, ctx: BinaryControllerContext, emit: Emit) -> None:
        emit(
            BinarySnapshot(
                original=ctx.original,
                number=ctx.number,
                bits=tuple(ctx.bits),
                index=ctx.index,
                tick_count=ctx.tick_count,
                phase=ctx.phase,
                mode=ctx.mode,
            )
        )

    @action(emit=continue_run, text="tick после ret_comp в автоматическом режиме")
    def schedule_next(self, ctx: BinaryControllerContext, emit: Emit) -> None:
        emit()

    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, schedule_first_tick),
        target=check,
    )
    on_positive = transition(
        source=check,
        event=tick,
        guard=number_is_positive,
        actions=(count_tick, extract_bit, publish),
        target=wait,
    )
    on_zero = transition(
        source=check,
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
        target=check,
    )
    on_ret_step = transition(
        source=wait,
        event=ret_comp,
        otherwise=True,
        target=check,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress,),
        target=idle,
    )
    on_finish = transition(source=completed, event=finish, target=done)


__all__ = ["BinaryCodeController", "BinaryControllerContext"]
