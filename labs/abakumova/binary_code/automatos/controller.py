"""Controller-автомат построения двоичного кода числа."""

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
    BinarySnapshot,
    BinaryStepRecord,
    CalculationMode,
    SnapshotPhase,
    StartInput,
)


@dataclass
class BinaryContext(AutomatonContext):
    original: int = 0
    current: int = 0
    last_bit: int | None = None
    bits: list[int] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    tick_count: int = 0
    history: list[BinaryStepRecord] = field(default_factory=list)
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class BinaryController(ControllerAutomaton[BinaryContext]):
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

    @required_command(text="публикует снимок двоичного кода")
    def draw(self, snapshot: BinarySnapshot) -> None: ...

    @required_command(text="планирует следующее деление на 2")
    def continue_run(self) -> None: ...

    @guard(text="число равно нулю")
    def zero_request(self, ctx: BinaryContext, request: StartInput) -> bool:
        return abs(request.number) == 0

    @guard(text="режим пошаговый")
    def step_request(self, ctx: BinaryContext, request: StartInput) -> bool:
        return abs(request.number) > 0 and request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="после текущего деления частное > 0")
    def has_more_after_current(self, ctx: BinaryContext) -> bool:
        return (ctx.current // 2) > 0

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: BinaryContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: BinaryContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action
    def initialize(self, ctx: BinaryContext, request: StartInput) -> None:
        num = abs(request.number)
        ctx.original = num
        ctx.current = num
        ctx.mode = request.mode
        ctx.tick_count = 0
        ctx.history = []
        if num == 0:
            ctx.last_bit = 0
            ctx.bits = [0]
            ctx.history.append(BinaryStepRecord(1, 0, 0, 0))
            ctx.pending_phase = SnapshotPhase.COMPLETED
        else:
            ctx.last_bit = None
            ctx.bits = []
            ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="bit = current % 2; current //= 2")
    def extract_bit(self, ctx: BinaryContext) -> None:
        dividend = ctx.current
        q = dividend // 2
        bit = dividend % 2
        ctx.last_bit = bit
        ctx.bits.insert(0, bit)
        ctx.current = q
        ctx.tick_count += 1
        ctx.history.append(
            BinaryStepRecord(
                step_num=ctx.tick_count,
                dividend=dividend,
                quotient=q,
                bit=bit,
            )
        )
        if ctx.current == 0:
            ctx.pending_phase = SnapshotPhase.COMPLETED
        else:
            ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def reset_progress(self, ctx: BinaryContext) -> None:
        ctx.current = ctx.original
        ctx.last_bit = None
        ctx.bits = []
        ctx.tick_count = 0
        ctx.history = []
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: BinaryContext, emit: Emit) -> None:
        emit(
            BinarySnapshot(
                original=ctx.original,
                current=ctx.current,
                last_bit=ctx.last_bit,
                bits=tuple(ctx.bits),
                tick_count=ctx.tick_count,
                history=tuple(ctx.history),
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: BinaryContext, emit: Emit) -> None:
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
        actions=(extract_bit, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_more_after_current,
        actions=(extract_bit, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(extract_bit, publish_snapshot),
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


__all__ = ["BinaryContext", "BinaryController"]
