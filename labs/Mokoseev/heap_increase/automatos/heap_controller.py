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
    HeapSnapshot,
    SnapshotPhase,
    StartInput,
    SwapStep,
    needs_sift,
)


@dataclass
class HeapContext(AutomatonContext):

    original: tuple[int, ...] = ()
    values: list[int] = field(default_factory=list)
    start_index: int = 1
    index: int = 1
    key: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    steps: list[SwapStep] = field(default_factory=list)
    failed: bool = False
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class HeapController(ControllerAutomaton[HeapContext]):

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
    def draw(self, snapshot: HeapSnapshot) -> None: ...

    @required_command(text="планирует следующий вычислительный шаг")
    def continue_run(self) -> None: ...

    @guard(text="k < A[i] или цикл while не выполняется ни разу")
    def immediate_request(self, ctx: HeapContext, request: StartInput) -> bool:
        return not needs_sift(request)

    @guard(text="режим пошаговый")
    def step_request(self, ctx: HeapContext, request: StartInput) -> bool:
        return needs_sift(request) and request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="после текущего обмена условие while ещё истинно")
    def has_more_after_current(self, ctx: HeapContext) -> bool:
        parent = ctx.index // 2
        return parent > 1 and ctx.values[parent // 2 - 1] < ctx.values[ctx.index - 1]

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action(text="if k < A[i] then fail; иначе A[i] := k")
    def initialize(self, ctx: HeapContext, request: StartInput) -> None:
        ctx.original = request.values
        ctx.values = list(request.values)
        ctx.start_index = ctx.index = request.index
        ctx.key = request.key
        ctx.mode = request.mode
        ctx.steps = []
        ctx.failed = request.key < ctx.values[request.index - 1]
        if not ctx.failed:
            ctx.values[request.index - 1] = request.key
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="A[i] ↔ A[⌊i/2⌋]; i := ⌊i/2⌋")
    def swap_up(self, ctx: HeapContext) -> None:
        child = ctx.index
        parent = child // 2
        a = ctx.values
        a[child - 1], a[parent - 1] = a[parent - 1], a[child - 1]
        ctx.index = parent
        ctx.steps.append(SwapStep(child, parent, tuple(a)))

    @action
    def mark_running(self, ctx: HeapContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: HeapContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: HeapContext) -> None:
        ctx.values = list(ctx.original)
        ctx.index = ctx.start_index
        ctx.steps = []
        ctx.failed = False
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: HeapContext, emit: Emit) -> None:
        emit(
            HeapSnapshot(
                tuple(ctx.values),
                ctx.index,
                ctx.key,
                tuple(ctx.steps),
                ctx.failed,
                ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: HeapContext, emit: Emit) -> None:
        emit()

    on_immediate_start = transition(
        source=idle,
        event=start,
        guard=immediate_request,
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
        actions=(swap_up, mark_running, publish_snapshot),
        target=publishing,
    )
    on_last_step_tick = transition(
        source=running_step,
        event=tick,
        otherwise=True,
        actions=(swap_up, mark_completed, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_more_after_current,
        actions=(swap_up, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(swap_up, mark_completed, publish_snapshot),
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


__all__ = ["HeapContext", "HeapController"]