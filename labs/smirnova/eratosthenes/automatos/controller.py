"""Controller автомата алгоритма «Решето Эратосфена»."""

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
    EratosthenesSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    StepRecord,
)


@dataclass
class EratosthenesContext(AutomatonContext):
    """Переменные модели Решета Эратосфена (n, B, x, y) и счётчики тиков."""

    n: int = 0
    remaining: set[int] = field(default_factory=set)
    primes: list[int] = field(default_factory=list)
    crossed: set[int] = field(default_factory=set)
    current_x: int | None = None
    last_y: int | None = None
    last_crossed: list[int] = field(default_factory=list)
    step_count: int = 0
    outer_ticks: int = 0
    inner_ticks: int = 0
    history: list[StepRecord] = field(default_factory=list)
    mode: ExecutionMode = ExecutionMode.STEP_BY_STEP
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class EratosthenesController(ControllerAutomaton[EratosthenesContext]):
    """Находит все простые числа <= n, по одному простому x на шаг tick."""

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

    @required_command(text="передаёт снимок состояния решета на отрисовку")
    def draw(self, snapshot: EratosthenesSnapshot) -> None: ...

    @required_command(text="планирует следующий шаг в автоматическом режиме")
    def continue_run(self) -> None: ...

    @guard(text="n < 2 (множество B сразу пусто)")
    def is_empty_range(
        self,
        ctx: EratosthenesContext,
        request: StartInput,
    ) -> bool:
        return request.n < 2

    @guard(text="выбран пошаговый режим и n >= 2")
    def is_step_mode(
        self,
        ctx: EratosthenesContext,
        request: StartInput,
    ) -> bool:
        return request.n >= 2 and request.mode is ExecutionMode.STEP_BY_STEP

    @guard(text="после текущего шага множество B останется непустым")
    def has_more_steps(self, ctx: EratosthenesContext) -> bool:
        if not ctx.remaining:
            return False
        x = min(ctx.remaining)
        x_sq = x * x
        return any(
            value != x and (value < x_sq or value % x != 0)
            for value in ctx.remaining
        )

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: EratosthenesContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение алгоритма")
    def pending_completed(self, ctx: EratosthenesContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action(text="n := input; B := {2..n}")
    def initialize(
        self,
        ctx: EratosthenesContext,
        request: StartInput,
    ) -> None:
        ctx.n = request.n
        ctx.remaining = set(range(2, request.n + 1)) if request.n >= 2 else set()
        ctx.primes = []
        ctx.crossed = set()
        ctx.current_x = None
        ctx.last_y = None
        ctx.last_crossed = []
        ctx.step_count = 0
        ctx.outer_ticks = 0
        ctx.inner_ticks = 0
        ctx.history = []
        ctx.mode = request.mode
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action(text="x := min(B); B := B - {x}; for y = x^2..n step x: B := B - {y}")
    def perform_step(self, ctx: EratosthenesContext) -> None:
        ctx.outer_ticks += 1

        x = min(ctx.remaining)
        ctx.remaining.remove(x)
        ctx.primes.append(x)

        y = x * x
        visited: list[int] = []
        newly_crossed: list[int] = []
        while y <= ctx.n:
            ctx.inner_ticks += 1
            visited.append(y)
            if y in ctx.remaining:
                ctx.remaining.remove(y)
                ctx.crossed.add(y)
                newly_crossed.append(y)
            y += x
        ctx.inner_ticks += 1

        ctx.current_x = x
        ctx.last_y = y
        ctx.last_crossed = newly_crossed
        ctx.step_count += 1
        ctx.history.append(
            StepRecord(
                step_index=ctx.step_count,
                prime=x,
                visited_multiples=tuple(visited),
                newly_crossed=tuple(newly_crossed),
            )
        )

    @action(text="финальная проверка B != empty (ложно): outer_ticks++")
    def count_final_check(self, ctx: EratosthenesContext) -> None:
        ctx.outer_ticks += 1

    @action
    def mark_running(self, ctx: EratosthenesContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: EratosthenesContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_state(self, ctx: EratosthenesContext) -> None:
        ctx.n = 0
        ctx.remaining.clear()
        ctx.primes.clear()
        ctx.crossed.clear()
        ctx.current_x = None
        ctx.last_y = None
        ctx.last_crossed.clear()
        ctx.step_count = 0
        ctx.outer_ticks = 0
        ctx.inner_ticks = 0
        ctx.history.clear()
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: EratosthenesContext, emit: Emit) -> None:
        emit(
            EratosthenesSnapshot(
                n=ctx.n,
                remaining=tuple(sorted(ctx.remaining)),
                primes=tuple(ctx.primes),
                crossed=tuple(sorted(ctx.crossed)),
                current_x=ctx.current_x,
                last_y=ctx.last_y,
                last_crossed=tuple(ctx.last_crossed),
                step_count=ctx.step_count,
                outer_ticks=ctx.outer_ticks,
                inner_ticks=ctx.inner_ticks,
                tick_count=ctx.outer_ticks + ctx.inner_ticks,
                history=tuple(ctx.history),
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: EratosthenesContext, emit: Emit) -> None:
        emit()

    on_empty_start = transition(
        source=idle,
        event=start,
        guard=is_empty_range,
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


__all__ = ["EratosthenesContext", "EratosthenesController"]