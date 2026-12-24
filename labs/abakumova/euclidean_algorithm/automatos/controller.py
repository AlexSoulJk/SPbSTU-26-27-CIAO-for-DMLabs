"""Controller-автомат алгоритма Евклида."""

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
    CalculationMode,
    EuclidSnapshot,
    EuclidStepRecord,
    SnapshotPhase,
    StartInput,
)


@dataclass
class EuclidContext(AutomatonContext):
    init_a: int = 0
    init_b: int = 0
    a: int = 0
    b: int = 0
    remainder: int | None = None
    gcd: int | None = None
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    tick_count: int = 0
    history: list[EuclidStepRecord] = field(default_factory=list)
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class EuclidController(ControllerAutomaton[EuclidContext]):
    idle = State(initial=True)
    running_step = State()
    running_all = State()
    publishing = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command(text="публикует снимок НОД")
    def draw(self, snapshot: EuclidSnapshot) -> None: ...

    @required_command(text="планирует следующий шаг деления")
    def continue_run(self) -> None: ...

    @guard(text="одно из чисел равно нулю")
    def zero_request(self, ctx: EuclidContext, request: StartInput) -> bool:
        return abs(request.a) == 0 or abs(request.b) == 0

    @guard(text="режим пошаговый")
    def step_request(self, ctx: EuclidContext, request: StartInput) -> bool:
        return (
            abs(request.a) > 0
            and abs(request.b) > 0
            and request.mode is CalculationMode.STEP_BY_STEP
        )

    @guard(text="остаток от деления не равен нулю")
    def has_nonzero_remainder_after_step(self, ctx: EuclidContext) -> bool:
        return (ctx.a % ctx.b) != 0

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: EuclidContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: EuclidContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action
    def initialize(self, ctx: EuclidContext, request: StartInput) -> None:
        a = abs(request.a)
        b = abs(request.b)
        ctx.init_a = a
        ctx.init_b = b
        ctx.a = a
        ctx.b = b
        ctx.mode = request.mode
        ctx.remainder = None
        ctx.tick_count = 0
        ctx.history = []
        if a == 0 or b == 0:
            ctx.gcd = max(a, b)
            ctx.pending_phase = SnapshotPhase.COMPLETED
        else:
            ctx.gcd = None
            ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="q = a // b; r = a % b; a = b; b = r")
    def divide_step(self, ctx: EuclidContext) -> None:
        dividend = ctx.a
        divisor = ctx.b
        q = dividend // divisor
        r = dividend % divisor
        ctx.tick_count += 1
        ctx.history.append(
            EuclidStepRecord(
                step_num=ctx.tick_count,
                dividend=dividend,
                divisor=divisor,
                quotient=q,
                remainder=r,
            )
        )
        ctx.remainder = r
        ctx.a = divisor
        ctx.b = r
        if ctx.b == 0:
            ctx.gcd = ctx.a
            ctx.pending_phase = SnapshotPhase.COMPLETED
        else:
            ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def reset_progress(self, ctx: EuclidContext) -> None:
        ctx.a = ctx.init_a
        ctx.b = ctx.init_b
        ctx.remainder = None
        ctx.gcd = None
        ctx.tick_count = 0
        ctx.history = []
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: EuclidContext, emit: Emit) -> None:
        emit(
            EuclidSnapshot(
                a=ctx.a,
                b=ctx.b,
                remainder=ctx.remainder,
                gcd=ctx.gcd,
                tick_count=ctx.tick_count,
                history=tuple(ctx.history),
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: EuclidContext, emit: Emit) -> None:
        emit()

    on_zero_start = transition(
        source=idle,
        event=start,
        guard=zero_request,
        actions=(initialize, publish_snapshot),
        target=publishing,
    )
    on_step_start = transition(
        source=idle,
        event=start,
        guard=step_request,
        actions=(initialize,),
        target=running_step,
    )
    on_automatic_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(initialize, schedule_next),
        target=running_all,
    )
    on_step_tick = transition(
        source=running_step,
        event=tick,
        actions=(divide_step, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_nonzero_remainder_after_step,
        actions=(divide_step, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(divide_step, publish_snapshot),
        target=publishing,
    )
    on_running_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_running,
        target=running_step,
    )
    on_completed_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_completed,
        target=completed,
    )
    on_idle_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        otherwise=True,
        target=idle,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress, publish_snapshot),
        target=publishing,
    )
    on_finish = transition(source=completed, event=finish, target=done)


__all__ = ["EuclidContext", "EuclidController"]
