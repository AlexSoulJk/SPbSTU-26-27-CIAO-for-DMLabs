
"""Controller-автомат алгоритма Евклида."""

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
    CalculationMode,
    EuclideanSnapshot,
    SnapshotPhase,
    StartInput,
)


@dataclass
class EuclideanContext(AutomatonContext):
    """Данные алгоритма Евклида."""

    a: int = 0
    b: int = 0
    initial_a: int = 0
    initial_b: int = 0
    r: int | None = None

    mode: CalculationMode = CalculationMode.STEP_BY_STEP

    iterations: int = 0
    tick_count: int = 0

    phase: SnapshotPhase = SnapshotPhase.IDLE


class EuclideanController(ControllerAutomaton[EuclideanContext]):
    """Выполняет вычисление НОД двух чисел."""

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
    def draw(self, snapshot: EuclideanSnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard(text="алгоритм уже завершён")
    def trivial_request(
        self,
        ctx: EuclideanContext,
        request: StartInput,
    ) -> bool:
        return request.b == 0

    @guard(text="выбран пошаговый режим")
    def step_request(
        self,
        ctx: EuclideanContext,
        request: StartInput,
    ) -> bool:
        return (
            request.b > 0
            and request.mode is CalculationMode.STEP_BY_STEP
        )

    @guard(text="алгоритм выполняется пошагово")
    def pending_step(self, ctx: EuclideanContext) -> bool:
        return (
            ctx.phase is SnapshotPhase.RUNNING
            and ctx.mode is CalculationMode.STEP_BY_STEP
        )

    @guard(text="алгоритм выполняется автоматически")
    def pending_automatic(self, ctx: EuclideanContext) -> bool:
        return (
            ctx.phase is SnapshotPhase.RUNNING
            and ctx.mode is CalculationMode.RUN_TO_COMPLETION
        )

    @guard(text="вычисление завершено")
    def pending_completed(self, ctx: EuclideanContext) -> bool:
        return ctx.phase is SnapshotPhase.COMPLETED

    @action
    def initialize(
        self,
        ctx: EuclideanContext,
        request: StartInput,
    ) -> None:
        ctx.a = request.a
        ctx.b = request.b

        ctx.initial_a = request.a
        ctx.initial_b = request.b

        ctx.r = None
        ctx.mode = request.mode

        ctx.iterations = 0
        ctx.tick_count = 0

        ctx.phase = SnapshotPhase.IDLE

    @action(text="выполняет одну итерацию алгоритма Евклида")
    def perform_iteration(self, ctx: EuclideanContext) -> None:
        ctx.r = ctx.a % ctx.b

        ctx.a = ctx.b
        ctx.b = ctx.r

        ctx.iterations += 1
        ctx.tick_count += 1

        if ctx.b == 0:
            ctx.phase = SnapshotPhase.COMPLETED
        else:
            ctx.phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: EuclideanContext) -> None:
        ctx.phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: EuclideanContext) -> None:
        ctx.a = ctx.initial_a
        ctx.b = ctx.initial_b

        ctx.r = None
        ctx.iterations = 0
        ctx.tick_count = 0

        ctx.phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(
        self,
        ctx: EuclideanContext,
        emit: Emit,
    ) -> None:
        emit(
            EuclideanSnapshot(
                ctx.a,
                ctx.b,
                ctx.r,
                ctx.iterations,
                ctx.tick_count,
                ctx.phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(
        self,
        ctx: EuclideanContext,
        emit: Emit,
    ) -> None:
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
        actions=(perform_iteration, publish_snapshot),
        target=publishing,
    )

    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        actions=(perform_iteration, publish_snapshot),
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


__all__ = ["EuclideanContext", "EuclideanController"]
