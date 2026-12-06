
"""Controller-автомат алгоритма Bubble Sort."""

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
    SnapshotPhase,
    SortSnapshot,
    StartInput,
)


@dataclass
class SortContext(AutomatonContext):
    """Данные алгоритма сортировки."""

    values: list[int] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    i: int = 0
    j: int = 0
    comparisons: int = 0
    swaps: int = 0
    tick_count: int = 0
    phase: SnapshotPhase = SnapshotPhase.IDLE


class SortController(ControllerAutomaton[SortContext]):
    """Выполняет сортировку пузырьком."""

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

    @required_command
    def draw(self, snapshot: SortSnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard(text="массив содержит меньше двух элементов")
    def trivial_request(self, ctx: SortContext, request: StartInput) -> bool:
        return len(request.values) < 2

    @guard(text="выбран пошаговый режим")
    def step_request(self, ctx: SortContext, request: StartInput) -> bool:
        return (
            len(request.values) >= 2
            and request.mode is CalculationMode.STEP_BY_STEP
        )

    @guard(text="алгоритм выполняется пошагово")
    def pending_step(self, ctx: SortContext) -> bool:
        return (
            ctx.phase is SnapshotPhase.RUNNING
            and ctx.mode is CalculationMode.STEP_BY_STEP
        )

    @guard(text="алгоритм выполняется автоматически")
    def pending_automatic(self, ctx: SortContext) -> bool:
        return (
            ctx.phase is SnapshotPhase.RUNNING
            and ctx.mode is CalculationMode.RUN_TO_COMPLETION
        )

    @guard(text="сортировка завершена")
    def pending_completed(self, ctx: SortContext) -> bool:
        return ctx.phase is SnapshotPhase.COMPLETED

    @guard(text="состояние сброшено")
    def pending_idle(self, ctx: SortContext) -> bool:
        return ctx.phase is SnapshotPhase.IDLE

    @action
    def initialize(self, ctx: SortContext, request: StartInput) -> None:
        ctx.values = list(request.values)
        ctx.mode = request.mode
        ctx.i = ctx.j = 0
        ctx.comparisons = ctx.swaps = ctx.tick_count = 0
        ctx.phase = SnapshotPhase.IDLE

    @action(text="сравнивает соседние элементы и при необходимости меняет их местами")
    def perform_comparison(self, ctx: SortContext) -> None:
        if ctx.values[ctx.j] > ctx.values[ctx.j + 1]:
            ctx.values[ctx.j], ctx.values[ctx.j + 1] = (
                ctx.values[ctx.j + 1],
                ctx.values[ctx.j],
            )
            ctx.swaps += 1

        ctx.comparisons += 1
        ctx.tick_count += 1
        ctx.j += 1

        if ctx.j >= len(ctx.values) - ctx.i - 1:
            ctx.i += 1
            ctx.j = 0

        if ctx.i >= len(ctx.values) - 1:
            ctx.phase = SnapshotPhase.COMPLETED
        else:
            ctx.phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: SortContext) -> None:
        ctx.phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: SortContext) -> None:
        ctx.i = ctx.j = 0
        ctx.comparisons = ctx.swaps = ctx.tick_count = 0
        ctx.phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: SortContext, emit: Emit) -> None:
        emit(
            SortSnapshot(
                tuple(ctx.values),
                ctx.i,
                ctx.j,
                ctx.comparisons,
                ctx.swaps,
                ctx.tick_count,
                ctx.phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: SortContext, emit: Emit) -> None:
        emit()

    on_trivial_start = transition(
        source=idle,
        event=start,
        guard=trivial_request,
        actions=(initialize, mark_completed, publish_snapshot),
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
        actions=(perform_comparison, publish_snapshot),
        target=publishing,
    )

    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        actions=(perform_comparison, publish_snapshot),
        target=publishing,
    )

    on_step_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_step,
        target=running_step,
    )

    on_automatic_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_automatic,
        actions=(schedule_next,),
        target=running_all,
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

    on_finish = transition(
        source=completed,
        event=finish,
        target=done,
    )


__all__ = ["SortContext", "SortController"]
