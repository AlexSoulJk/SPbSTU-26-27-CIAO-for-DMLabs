"""Controller автомата Окучивания"""
from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import CalculationMode, StartInput, HeapSnapshot, SnapshotPhase


@dataclass
class HeapContext(AutomatonContext):
    values: list[int] = field(default_factory=list)
    n: int = 0
    i: int = 0
    l: int = 0
    r: int = 0
    m: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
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

    @required_command
    def draw(self, snapshot: HeapSnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard
    def is_step(self, ctx: HeapContext, request: StartInput) -> bool:
        return request.mode is CalculationMode.STEP_BY_STEP

    @guard
    def has_more(self, ctx: HeapContext) -> bool:
        return ctx.i >= 1

    @guard
    def need_swap(self, ctx: HeapContext) -> bool:
        return ctx.i != ctx.m

    @guard
    def pending_running(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard
    def pending_completed(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @guard
    def pending_running_swap(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING and ctx.i != ctx.m

    @guard
    def pending_running_no_swap(self, ctx: HeapContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING and ctx.i == ctx.m

    @action
    def initialize(self, ctx: HeapContext, request: StartInput) -> None:
        ctx.values = list(request.values)
        ctx.n = len(ctx.values)
        ctx.i = ctx.n // 2
        ctx.l = 0
        ctx.r = 0
        ctx.m = 0
        ctx.mode = request.mode
        ctx.pending_phase = SnapshotPhase.IDLE

    @action
    def reset_initialize(self, ctx: HeapContext) -> None:
        ctx.i = ctx.n // 2
        ctx.l = 0
        ctx.r = 0
        ctx.m = 0
        ctx.pending_phase = SnapshotPhase.IDLE

    @action
    def compute_children(self, ctx: HeapContext) -> None:
        ctx.l = 2 * ctx.i
        ctx.r = 2 * ctx.i + 1
        ctx.m = ctx.i

    @action
    def compare_left(self, ctx: HeapContext) -> None:
        if ctx.l <= ctx.n and ctx.values[ctx.l - 1] > ctx.values[ctx.m - 1]:
            ctx.m = ctx.l

    @action
    def compare_right(self, ctx: HeapContext) -> None:
        if ctx.r <= ctx.n and ctx.values[ctx.r - 1] > ctx.values[ctx.m - 1]:
            ctx.m = ctx.r

    @action
    def do_swap(self, ctx: HeapContext) -> None:
        ctx.values[ctx.i - 1], ctx.values[ctx.m - 1] = (
            ctx.values[ctx.m - 1],
            ctx.values[ctx.i - 1],
        )
        ctx.i = ctx.m

    @action
    def decrease_i(self, ctx: HeapContext) -> None:
        ctx.i -= 1

    @action
    def mark_running(self, ctx: HeapContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: HeapContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action(emit=draw)
    def publish_snapshot(self, ctx: HeapContext, emit: Emit) -> None:
        emit(HeapSnapshot(tuple(ctx.values), ctx.i, ctx.l, ctx.r, ctx.m, ctx.pending_phase))

    @action(emit=continue_run)
    def schedule_next(self, ctx: HeapContext, emit: Emit) -> None:
        emit()

    on_start_step = transition(
        source=idle, event=start, guard=is_step,
        actions=(initialize, mark_running),
        target=running_step,
    )
    on_start_auto = transition(
        source=idle, event=start, otherwise=True,
        actions=(initialize, schedule_next),
        target=running_all,
    )
    on_tick = transition(
        source=running_step, event=tick, guard=has_more,
        actions=(compute_children, compare_left, compare_right, mark_running, publish_snapshot),
        target=publishing,
    )
    on_last_tick = transition(
        source=running_step, event=tick, otherwise=True,
        actions=(mark_completed, publish_snapshot),
        target=publishing,
    )
    on_auto_tick = transition(
        source=running_all, event=tick, guard=has_more,
        actions=(compute_children, compare_left, compare_right, schedule_next),
        target=running_all,
    )
    on_last_auto_tick = transition(
        source=running_all, event=tick, otherwise=True,
        actions=(mark_completed, publish_snapshot),
        target=publishing,
    )
    on_running_draw_swap = transition(
        source=publishing, event=draw_completed, guard=pending_running_swap,
        actions=(do_swap, publish_snapshot),
        target=publishing,
    )
    on_running_draw_no_swap = transition(
        source=publishing, event=draw_completed, guard=pending_running_no_swap,
        actions=(decrease_i,),
        target=running_step,
    )
    on_completed_draw_completed = transition(
        source=publishing, event=draw_completed, guard=pending_completed,
        target=completed,
    )
    on_idle_draw_completed = transition(
        source=publishing, event=draw_completed, otherwise=True,
        target=idle,
    )
    on_reset = transition(
        source=completed, event=reset,
        actions=(reset_initialize, mark_running, publish_snapshot),
        target=publishing,
    )
    on_finish = transition(source=completed, event=finish, target=done)