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
    CompareStep,
    SearchSnapshot,
    SnapshotPhase,
    StartInput,
    needs_compare,
)


@dataclass
class BfCalcContext(AutomatonContext):

    rows: tuple[tuple[int, ...], ...] = ()
    x: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    i: int = 0
    j: int = 0
    steps: list[CompareStep] = field(default_factory=list)
    result: int | None = None
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class BfCalcController(ControllerAutomaton[BfCalcContext]):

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

    @required_command(text="публикует доменный снимок")
    def draw(self, snapshot: SearchSnapshot) -> None: ...

    @required_command(text="планирует следующий вычислительный шаг")
    def continue_run(self) -> None: ...

    @guard(text="k = 0 или n = 0, сравнивать нечего")
    def empty_request(self, ctx: BfCalcContext, request: StartInput) -> bool:
        return not needs_compare(request)

    @guard(text="режим пошаговый")
    def step_request(self, ctx: BfCalcContext, request: StartInput) -> bool:
        return needs_compare(request) and request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="после текущего сравнения алгоритм продолжается")
    def has_more_after_current(self, ctx: BfCalcContext) -> bool:
        if ctx.rows[ctx.i][ctx.j] != ctx.x[ctx.j]:
            return ctx.i + 1 < len(ctx.rows)
        return ctx.j + 1 < len(ctx.x)

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: BfCalcContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: BfCalcContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action(text="rows := f; x := x; i := 1; j := 1; пустой ввод: return 0")
    def initialize(self, ctx: BfCalcContext, request: StartInput) -> None:
        ctx.rows = request.rows
        ctx.x = request.x
        ctx.mode = request.mode
        ctx.i = ctx.j = 0
        ctx.steps = []
        ctx.result = None if needs_compare(request) else 0
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="сравнить f[i, j] и x[j]; != → next for i; конец x → return 1")
    def compare_current(self, ctx: BfCalcContext) -> None:
        value = ctx.rows[ctx.i][ctx.j]
        expected = ctx.x[ctx.j]
        equal = value == expected
        ctx.steps.append(CompareStep(ctx.i + 1, ctx.j + 1, value, expected, equal))
        if not equal:
            ctx.i += 1
            ctx.j = 0
            if ctx.i == len(ctx.rows):
                ctx.result = 0
        else:
            ctx.j += 1
            if ctx.j == len(ctx.x):
                ctx.result = 1

    @action
    def mark_running(self, ctx: BfCalcContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: BfCalcContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: BfCalcContext) -> None:
        ctx.i = ctx.j = 0
        ctx.steps = []
        ctx.result = None
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: BfCalcContext, emit: Emit) -> None:
        emit(
            SearchSnapshot(
                ctx.rows,
                ctx.x,
                tuple(ctx.steps),
                ctx.result,
                ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: BfCalcContext, emit: Emit) -> None:
        emit()

    on_empty_start = transition(
        source=idle,
        event=start,
        guard=empty_request,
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
        guard=has_more_after_current,
        actions=(compare_current, mark_running, publish_snapshot),
        target=publishing,
    )
    on_last_step_tick = transition(
        source=running_step,
        event=tick,
        otherwise=True,
        actions=(compare_current, mark_completed, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_more_after_current,
        actions=(compare_current, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(compare_current, mark_completed, publish_snapshot),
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


__all__ = ["BfCalcContext", "BfCalcController"]