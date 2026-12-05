"""Автомат Controller алгоритма «Сортировка пузырьком»."""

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

from ..contracts import BubbleSnapshot, SnapshotPhase, StartInput, StepAction


@dataclass
class BubbleContext(AutomatonContext):
    """Переменные модели Controller из отчёта (0-индексация массива A)."""

    values: list[int] = field(default_factory=list)
    n: int = 0
    i: int = 0
    j: int = 0
    compared_j: int | None = None
    compared_left: int | None = None
    compared_right: int | None = None
    comparisons: int = 0
    swaps: int = 0
    tick_count: int = 0
    step_count: int = 0
    act: StepAction = StepAction.INIT
    phase: SnapshotPhase = SnapshotPhase.IDLE


class BubbleController(ControllerAutomaton[BubbleContext]):
    """Сортирует массив A по возрастанию методом пузырька (по отчёту)."""

    start_state = State(initial=True)
    check_outer = State()
    check_inner = State()
    compare = State()
    wait = State()
    wait_finish = State()
    completed = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish_cmd(self) -> None: ...

    @required_command(text="передаёт снимок массива в View")
    def draw(self, snapshot: BubbleSnapshot) -> None: ...

    @required_command(text="генерирует внутренний tick")
    def emit_tick(self) -> None: ...

    @guard(text="i < n - 1")
    def outer_continue(self, ctx: BubbleContext) -> bool:
        return ctx.i < ctx.n - 1

    @guard(text="j < n - i - 1")
    def inner_continue(self, ctx: BubbleContext) -> bool:
        return ctx.j < ctx.n - ctx.i - 1

    @guard(text="A[j] > A[j + 1]")
    def need_swap(self, ctx: BubbleContext) -> bool:
        return ctx.values[ctx.j] > ctx.values[ctx.j + 1]

    @action(text="i := 0, j := 0")
    def initialize(self, ctx: BubbleContext, request: StartInput) -> None:
        ctx.values = list(request.values)
        ctx.n = len(ctx.values)
        ctx.i = 0
        ctx.j = 0
        ctx.compared_j = None
        ctx.compared_left = None
        ctx.compared_right = None
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.act = StepAction.INIT
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="tick_count += 1")
    def count_tick(self, ctx: BubbleContext) -> None:
        ctx.tick_count += 1

    @action(text="j := 0")
    def reset_inner_index(self, ctx: BubbleContext) -> None:
        ctx.j = 0

    @action(text="i := i + 1")
    def advance_outer(self, ctx: BubbleContext) -> None:
        ctx.i += 1

    @action(text="swap(A[j], A[j + 1]), j := j + 1")
    def swap_and_advance(self, ctx: BubbleContext) -> None:
        idx = ctx.j
        left = ctx.values[idx]
        right = ctx.values[idx + 1]
        ctx.compared_j = idx
        ctx.compared_left = left
        ctx.compared_right = right
        temp = ctx.values[idx]
        ctx.values[idx] = ctx.values[idx + 1]
        ctx.values[idx + 1] = temp
        ctx.j += 1
        ctx.comparisons += 1
        ctx.swaps += 1
        ctx.step_count += 1
        ctx.act = StepAction.SWAP
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="j := j + 1")
    def keep_and_advance(self, ctx: BubbleContext) -> None:
        idx = ctx.j
        ctx.compared_j = idx
        ctx.compared_left = ctx.values[idx]
        ctx.compared_right = ctx.values[idx + 1]
        ctx.j += 1
        ctx.comparisons += 1
        ctx.step_count += 1
        ctx.act = StepAction.NO_SWAP
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="done")
    def mark_done(self, ctx: BubbleContext) -> None:
        ctx.compared_j = None
        ctx.compared_left = None
        ctx.compared_right = None
        ctx.act = StepAction.DONE
        ctx.phase = SnapshotPhase.COMPLETED

    @action(text="сброс переменных")
    def reset_context(self, ctx: BubbleContext) -> None:
        ctx.i = 0
        ctx.j = 0
        ctx.compared_j = None
        ctx.compared_left = None
        ctx.compared_right = None
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.act = StepAction.INIT
        ctx.phase = SnapshotPhase.IDLE

    @action(emit=emit_tick)
    def send_tick(self, ctx: BubbleContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def send_draw(self, ctx: BubbleContext, emit: Emit) -> None:
        sorted_tail = ctx.n if ctx.phase is SnapshotPhase.COMPLETED else ctx.i
        emit(
            BubbleSnapshot(
                values=tuple(ctx.values),
                i=ctx.i,
                j=ctx.j,
                compared_j=ctx.compared_j,
                compared_left=ctx.compared_left,
                compared_right=ctx.compared_right,
                sorted_tail=sorted_tail,
                comparisons=ctx.comparisons,
                swaps=ctx.swaps,
                tick_count=ctx.tick_count,
                step_count=ctx.step_count,
                act=ctx.act,
                phase=ctx.phase,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize, send_tick),
        target=check_outer,
    )
    on_outer_continue = transition(
        source=check_outer,
        event=tick,
        guard=outer_continue,
        actions=(count_tick, reset_inner_index, send_tick),
        target=check_inner,
    )
    on_outer_done = transition(
        source=check_outer,
        event=tick,
        otherwise=True,
        actions=(count_tick, mark_done, send_draw),
        target=wait_finish,
    )
    on_inner_continue = transition(
        source=check_inner,
        event=tick,
        guard=inner_continue,
        actions=(count_tick, send_tick),
        target=compare,
    )
    on_inner_done = transition(
        source=check_inner,
        event=tick,
        otherwise=True,
        actions=(count_tick, advance_outer, send_tick),
        target=check_outer,
    )
    on_compare_swap = transition(
        source=compare,
        event=tick,
        guard=need_swap,
        actions=(count_tick, swap_and_advance, send_draw),
        target=wait,
    )
    on_compare_keep = transition(
        source=compare,
        event=tick,
        otherwise=True,
        actions=(count_tick, keep_and_advance, send_draw),
        target=wait,
    )
    on_wait_continue = transition(
        source=wait,
        event=ret_comp,
        actions=(send_tick,),
        target=check_inner,
    )
    on_wait_reset = transition(
        source=wait,
        event=reset,
        actions=(reset_context,),
        target=start_state,
    )
    on_finish_drawn = transition(
        source=wait_finish,
        event=ret_comp,
        target=completed,
    )
    on_completed_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_context,),
        target=start_state,
    )
    on_completed_finish = transition(
        source=completed,
        event=finish_cmd,
        target=finish,
    )


__all__ = ["BubbleContext", "BubbleController"]
