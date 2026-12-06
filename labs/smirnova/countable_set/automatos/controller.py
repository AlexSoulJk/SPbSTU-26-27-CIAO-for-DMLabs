"""Controller автомата перечисления конечных подмножеств натуральных чисел."""

from __future__ import annotations

from collections import deque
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
    CountableSetSnapshot,
    ExecutionMode,
    SnapshotPhase,
    StartInput,
    Subset,
)


@dataclass
class CountableSetContext(AutomatonContext):
    """Переменные автомата Controller (n, Q, S и история для визуализации)."""

    n: int = 0
    queue: deque[Subset] = field(default_factory=deque)
    extracted: Subset | None = None
    current: Subset | None = None
    history: list[Subset] = field(default_factory=list)
    step_count: int = 0
    target_steps: int = 0
    mode: ExecutionMode = ExecutionMode.STEP_BY_STEP
    n_incremented: bool = False
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class CountableSetController(ControllerAutomaton[CountableSetContext]):
    """Генерирует конечные подмножества N по одному за каждый переход tick."""

    idle = State(initial=True)
    ready_step = State()
    running_batch = State()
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

    @required_command(text="отправляет снимок состояния на отрисовку")
    def draw(self, snapshot: CountableSetSnapshot) -> None: ...

    @required_command(text="планирует следующий шаг в пакетном режиме")
    def continue_run(self) -> None: ...

    @guard(text="выбран пошаговый режим")
    def is_step_mode(self, ctx: CountableSetContext, request: StartInput) -> bool:
        return request.mode is ExecutionMode.STEP_BY_STEP

    @guard(text="пакетный режим с 0 шагов")
    def is_zero_batch(self, ctx: CountableSetContext, request: StartInput) -> bool:
        return request.mode is ExecutionMode.RUN_N_STEPS and request.target_steps == 0

    @guard(text="в голове очереди пустое множество S")
    def front_is_empty(self, ctx: CountableSetContext) -> bool:
        return bool(ctx.queue) and len(ctx.queue[0]) == 0

    @guard(text="есть ещё шаги и S пустое множество")
    def batch_continue_empty(self, ctx: CountableSetContext) -> bool:
        return (
            ctx.step_count + 1 < ctx.target_steps
            and bool(ctx.queue)
            and len(ctx.queue[0]) == 0
        )

    @guard(text="есть ещё шаги и S не равно пустому множеству")
    def batch_continue_non_empty(self, ctx: CountableSetContext) -> bool:
        return (
            ctx.step_count + 1 < ctx.target_steps
            and bool(ctx.queue)
            and len(ctx.queue[0]) > 0
        )

    @guard(text="последний шаг и S пустое множество")
    def batch_last_empty(self, ctx: CountableSetContext) -> bool:
        return (
            ctx.step_count + 1 >= ctx.target_steps
            and bool(ctx.queue)
            and len(ctx.queue[0]) == 0
        )

    @guard(text="ожидается продолжение пошагового режима")
    def pending_step_ready(self, ctx: CountableSetContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.STEP_READY

    @guard(text="ожидается завершение пакетного прогона")
    def pending_completed(self, ctx: CountableSetContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action(text="n := 0; Q.push(empty_set); yield empty_set")
    def initialize(self, ctx: CountableSetContext, request: StartInput) -> None:
        empty: Subset = ()
        ctx.n = 0
        ctx.queue = deque([empty])
        ctx.extracted = None
        ctx.current = empty
        ctx.history = [empty]
        ctx.step_count = 0
        ctx.target_steps = request.target_steps
        ctx.mode = request.mode
        ctx.n_incremented = False
        ctx.pending_phase = SnapshotPhase.STEP_READY

    @action(text="S := Q.pop(); n := n + 1; Q.push(S); S := S + n; Q.push(S)")
    def step_empty_subset(self, ctx: CountableSetContext) -> None:
        extracted = ctx.queue.popleft()
        ctx.n += 1
        ctx.queue.append(extracted)
        created = (*extracted, ctx.n)
        ctx.queue.append(created)
        ctx.extracted = extracted
        ctx.current = created
        ctx.n_incremented = True
        ctx.step_count += 1
        ctx.history.append(created)

    @action(text="S := Q.pop(); Q.push(S); S := S + n; Q.push(S)")
    def step_non_empty_subset(self, ctx: CountableSetContext) -> None:
        extracted = ctx.queue.popleft()
        ctx.queue.append(extracted)
        created = (*extracted, ctx.n)
        ctx.queue.append(created)
        ctx.extracted = extracted
        ctx.current = created
        ctx.n_incremented = False
        ctx.step_count += 1
        ctx.history.append(created)

    @action
    def mark_step_ready(self, ctx: CountableSetContext) -> None:
        ctx.pending_phase = SnapshotPhase.STEP_READY

    @action
    def mark_completed(self, ctx: CountableSetContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_state(self, ctx: CountableSetContext) -> None:
        ctx.n = 0
        ctx.queue.clear()
        ctx.extracted = None
        ctx.current = None
        ctx.history.clear()
        ctx.step_count = 0
        ctx.target_steps = 0
        ctx.n_incremented = False
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: CountableSetContext, emit: Emit) -> None:
        emit(
            CountableSetSnapshot(
                n=ctx.n,
                queue=tuple(ctx.queue),
                extracted=ctx.extracted,
                current=ctx.current,
                history=tuple(ctx.history),
                step_count=ctx.step_count,
                n_incremented=ctx.n_incremented,
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: CountableSetContext, emit: Emit) -> None:
        emit()

    on_step_start = transition(
        source=idle,
        event=start,
        guard=is_step_mode,
        actions=(initialize, mark_step_ready, publish_snapshot),
        target=wait,
    )
    on_zero_batch_start = transition(
        source=idle,
        event=start,
        guard=is_zero_batch,
        actions=(initialize, mark_completed, publish_snapshot),
        target=wait,
    )
    on_batch_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(initialize, schedule_next),
        target=running_batch,
    )

    on_step_tick_empty = transition(
        source=ready_step,
        event=tick,
        guard=front_is_empty,
        actions=(step_empty_subset, mark_step_ready, publish_snapshot),
        target=wait,
    )
    on_step_tick_non_empty = transition(
        source=ready_step,
        event=tick,
        otherwise=True,
        actions=(step_non_empty_subset, mark_step_ready, publish_snapshot),
        target=wait,
    )

    on_batch_tick_continue_empty = transition(
        source=running_batch,
        event=tick,
        guard=batch_continue_empty,
        actions=(step_empty_subset, schedule_next),
        target=running_batch,
    )
    on_batch_tick_continue_non_empty = transition(
        source=running_batch,
        event=tick,
        guard=batch_continue_non_empty,
        actions=(step_non_empty_subset, schedule_next),
        target=running_batch,
    )
    on_batch_tick_last_empty = transition(
        source=running_batch,
        event=tick,
        guard=batch_last_empty,
        actions=(step_empty_subset, mark_completed, publish_snapshot),
        target=wait,
    )
    on_batch_tick_last_non_empty = transition(
        source=running_batch,
        event=tick,
        otherwise=True,
        actions=(step_non_empty_subset, mark_completed, publish_snapshot),
        target=wait,
    )

    on_wait_to_step = transition(
        source=wait,
        event=ret_comp,
        guard=pending_step_ready,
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


__all__ = ["CountableSetContext", "CountableSetController"]