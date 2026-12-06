"""Controller автомата алгоритма Евклида (нахождение НОД)."""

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
    EuclidSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StepRecord,
)


@dataclass
class EuclidContext(AutomatonContext):
    """Переменные модели алгоритма Евклида (a, b, r) и служебные счётчики."""

    initial_a: int = 0
    initial_b: int = 0
    a: int = 0
    b: int = 0
    r: int | None = None
    last_a: int | None = None
    last_b: int | None = None
    last_quotient: int | None = None
    step_count: int = 0
    tick_count: int = 0
    history: list[StepRecord] = field(default_factory=list)
    mode: ExecutionMode = ExecutionMode.STEP_BY_STEP
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class EuclidController(ControllerAutomaton[EuclidContext]):
    """Вычисляет gcd(a, b) по одному шагу деления с остатком на переход tick."""

    idle = State(initial=True)
    ready_step = State()
    running_all = State()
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

    @required_command(text="передаёт снимок (a, b, r) на отрисовку")
    def draw(self, snapshot: EuclidSnapshot) -> None: ...

    @required_command(text="планирует следующий шаг в автоматическом режиме")
    def continue_run(self) -> None: ...

    @guard(text="b == 0 сразу на входе")
    def is_zero_b(self, ctx: EuclidContext, request: StartInput) -> bool:
        return request.b == 0

    @guard(text="выбран пошаговый режим и b > 0")
    def is_step_mode(self, ctx: EuclidContext, request: StartInput) -> bool:
        return request.b > 0 and request.mode is ExecutionMode.STEP_BY_STEP

    @guard(text="b > 0 и после деления остаток ненулевой (a mod b > 0)")
    def has_more_steps(self, ctx: EuclidContext) -> bool:
        return ctx.b > 0 and (ctx.a % ctx.b) != 0

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: EuclidContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение алгоритма")
    def pending_completed(self, ctx: EuclidContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action(text="a, b := input")
    def initialize(self, ctx: EuclidContext, request: StartInput) -> None:
        ctx.initial_a = request.a
        ctx.initial_b = request.b
        ctx.a = request.a
        ctx.b = request.b
        ctx.r = None
        ctx.last_a = None
        ctx.last_b = None
        ctx.last_quotient = None
        ctx.step_count = 0
        ctx.tick_count = 0
        ctx.history = []
        ctx.mode = request.mode
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action(text="r := a mod b; a := b; b := r; tick_count++")
    def perform_step(self, ctx: EuclidContext) -> None:
        a_before = ctx.a
        b_before = ctx.b
        quotient, remainder = divmod(a_before, b_before)

        ctx.r = remainder
        ctx.a = b_before
        ctx.b = remainder
        ctx.last_a = a_before
        ctx.last_b = b_before
        ctx.last_quotient = quotient
        ctx.step_count += 1
        ctx.tick_count += 1
        ctx.history.append(
            StepRecord(
                step_index=ctx.step_count,
                a_before=a_before,
                b_before=b_before,
                quotient=quotient,
                remainder=remainder,
            )
        )

    @action(text="финальная проверка b > 0 (ложно): tick_count++")
    def count_final_check(self, ctx: EuclidContext) -> None:
        ctx.tick_count += 1

    @action
    def mark_running(self, ctx: EuclidContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: EuclidContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_state(self, ctx: EuclidContext) -> None:
        ctx.initial_a = 0
        ctx.initial_b = 0
        ctx.a = 0
        ctx.b = 0
        ctx.r = None
        ctx.last_a = None
        ctx.last_b = None
        ctx.last_quotient = None
        ctx.step_count = 0
        ctx.tick_count = 0
        ctx.history.clear()
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: EuclidContext, emit: Emit) -> None:
        emit(
            EuclidSnapshot(
                initial_a=ctx.initial_a,
                initial_b=ctx.initial_b,
                a=ctx.a,
                b=ctx.b,
                r=ctx.r,
                last_a=ctx.last_a,
                last_b=ctx.last_b,
                last_quotient=ctx.last_quotient,
                step_count=ctx.step_count,
                tick_count=ctx.tick_count,
                history=tuple(ctx.history),
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: EuclidContext, emit: Emit) -> None:
        emit()

    on_zero_b_start = transition(
        source=idle,
        event=start,
        guard=is_zero_b,
        actions=(initialize, count_final_check, mark_completed, publish_snapshot),
        target=wait,
    )
    on_step_start = transition(
        source=idle,
        event=start,
        guard=is_step_mode,
        actions=(initialize, mark_running, publish_snapshot),
        target=wait,
    )
    on_auto_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(initialize, schedule_next),
        target=running_all,
    )

    on_step_tick_continue = transition(
        source=ready_step,
        event=tick,
        guard=has_more_steps,
        actions=(perform_step, mark_running, publish_snapshot),
        target=wait,
    )
    on_step_tick_last = transition(
        source=ready_step,
        event=tick,
        otherwise=True,
        actions=(perform_step, count_final_check, mark_completed, publish_snapshot),
        target=wait,
    )

    on_auto_tick_continue = transition(
        source=running_all,
        event=tick,
        guard=has_more_steps,
        actions=(perform_step, schedule_next),
        target=running_all,
    )
    on_auto_tick_last = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(perform_step, count_final_check, mark_completed, publish_snapshot),
        target=wait,
    )

    on_wait_to_step = transition(
        source=wait,
        event=ret_comp,
        guard=pending_running,
        target=ready_step,
    )
    on_wait_to_completed = transition(
        source=wait,
        event=ret_comp,
        guard=pending_completed,
        target=completed,
    )
    on_wait_to_idle = transition(
        source=wait,
        event=ret_comp,
        otherwise=True,
        target=idle,
    )

    on_step_reset = transition(
        source=ready_step,
        event=reset,
        actions=(reset_state, publish_snapshot),
        target=wait,
    )
    on_completed_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_state, publish_snapshot),
        target=wait,
    )
    on_step_finish = transition(source=ready_step, event=finish, target=done)
    on_completed_finish = transition(source=completed, event=finish, target=done)


__all__ = ["EuclidContext", "EuclidController"]