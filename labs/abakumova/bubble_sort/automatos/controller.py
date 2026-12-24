"""Controller-автомат сортировки пузырьком."""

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
    BubbleSnapshot,
    BubbleStepRecord,
    CalculationMode,
    SnapshotPhase,
    StartInput,
)


@dataclass
class BubbleContext(AutomatonContext):
    initial_values: list[int] = field(default_factory=list)
    values: list[int] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    i: int = 0
    j: int = 0
    swapped_in_pass: bool = False
    swapped_last: bool = False
    swaps_count: int = 0
    tick_count: int = 0
    compare_pair: tuple[int, int] | None = None
    sorted_from: int = 0
    history: list[BubbleStepRecord] = field(default_factory=list)
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class BubbleController(ControllerAutomaton[BubbleContext]):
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

    @required_command(text="публикует снимок сортировки")
    def draw(self, snapshot: BubbleSnapshot) -> None: ...

    @required_command(text="планирует следующий шаг")
    def continue_run(self) -> None: ...

    @guard(text="длина массива <= 1")
    def trivial_request(self, ctx: BubbleContext, request: StartInput) -> bool:
        return len(request.values) <= 1

    @guard(text="режим пошаговый")
    def step_request(self, ctx: BubbleContext, request: StartInput) -> bool:
        return len(request.values) > 1 and request.mode is CalculationMode.STEP_BY_STEP

    @staticmethod
    def _will_finish_on_next_step(ctx: BubbleContext) -> bool:
        n = len(ctx.values)
        j = ctx.j
        swapped_in_pass = ctx.swapped_in_pass or (ctx.values[j] > ctx.values[j + 1])
        if j + 1 >= n - 1 - ctx.i:
            return not swapped_in_pass or (ctx.i + 1 >= n - 1)
        return False

    @guard(text="после текущего шага останутся сравнения")
    def has_more_after_current(self, ctx: BubbleContext) -> bool:
        return not self._will_finish_on_next_step(ctx)

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: BubbleContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: BubbleContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action
    def initialize(self, ctx: BubbleContext, request: StartInput) -> None:
        ctx.initial_values = list(request.values)
        ctx.values = list(request.values)
        ctx.mode = request.mode
        ctx.i = 0
        ctx.j = 0
        ctx.swapped_in_pass = False
        ctx.swapped_last = False
        ctx.swaps_count = 0
        ctx.tick_count = 0
        ctx.compare_pair = None
        ctx.sorted_from = 0 if len(ctx.values) <= 1 else len(ctx.values)
        ctx.history = []
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="сравнение и обмен соседних элементов")
    def compare_and_swap(self, ctx: BubbleContext) -> None:
        n = len(ctx.values)
        j = ctx.j
        left_val = ctx.values[j]
        right_val = ctx.values[j + 1]
        ctx.compare_pair = (j, j + 1)
        ctx.tick_count += 1

        if left_val > right_val:
            ctx.values[j], ctx.values[j + 1] = right_val, left_val
            ctx.swapped_in_pass = True
            ctx.swapped_last = True
            ctx.swaps_count += 1
        else:
            ctx.swapped_last = False

        ctx.j += 1
        if ctx.j >= n - 1 - ctx.i:
            ctx.sorted_from = n - 1 - ctx.i
            if not ctx.swapped_in_pass or ctx.i + 1 >= n - 1:
                ctx.sorted_from = 0
                ctx.compare_pair = None
                ctx.pending_phase = SnapshotPhase.COMPLETED
            else:
                ctx.i += 1
                ctx.j = 0
                ctx.swapped_in_pass = False
                ctx.pending_phase = SnapshotPhase.RUNNING
        else:
            ctx.pending_phase = SnapshotPhase.RUNNING

        ctx.history.append(
            BubbleStepRecord(
                step_num=ctx.tick_count,
                left_idx=j,
                right_idx=j + 1,
                left_val=left_val,
                right_val=right_val,
                swapped=ctx.swapped_last,
                values_after=tuple(ctx.values),
                sorted_from=ctx.sorted_from,
            )
        )

    @action
    def mark_completed(self, ctx: BubbleContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: BubbleContext) -> None:
        ctx.values = list(ctx.initial_values)
        ctx.i = 0
        ctx.j = 0
        ctx.swapped_in_pass = False
        ctx.swapped_last = False
        ctx.swaps_count = 0
        ctx.tick_count = 0
        ctx.compare_pair = None
        ctx.sorted_from = len(ctx.values)
        ctx.history = []
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: BubbleContext, emit: Emit) -> None:
        emit(
            BubbleSnapshot(
                values=tuple(ctx.values),
                compare_pair=ctx.compare_pair,
                sorted_from=ctx.sorted_from,
                swapped_last=ctx.swapped_last,
                swaps_count=ctx.swaps_count,
                tick_count=ctx.tick_count,
                history=tuple(ctx.history),
                phase=ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: BubbleContext, emit: Emit) -> None:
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
        actions=(compare_and_swap, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_more_after_current,
        actions=(compare_and_swap, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(compare_and_swap, publish_snapshot),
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


__all__ = ["BubbleContext", "BubbleController"]
