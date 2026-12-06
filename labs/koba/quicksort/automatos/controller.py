"""Автомат Controller алгоритма «Быстрая сортировка» (разбиение Ломуто)."""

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

from ..contracts import QuicksortSnapshot, SnapshotPhase, StartInput, StepAction


@dataclass
class QuicksortContext(AutomatonContext):
    """Переменные модели Controller (1-индексация для l, r, i, j)."""

    array: list[int] = field(default_factory=list)
    n: int = 0
    l: int = 1
    r: int = 0
    i: int = 0
    j: int = 1
    pivot: int | None = None
    pivot_pos: int | None = None
    stack: list[tuple[int, int]] = field(default_factory=list)
    fixed_indices: set[int] = field(default_factory=set)
    act: StepAction = StepAction.INIT
    tick_count: int = 0
    step_count: int = 0
    compared_index: int | None = None
    compared_value: int | None = None
    swapped_pair: tuple[int, int] | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class QuicksortController(ControllerAutomaton[QuicksortContext]):
    """Выполняет быструю сортировку с итеративным стеком границ [l..r]."""

    start_state = State(initial=True)
    stack_check = State()
    loop_check = State()
    cmp = State()
    wait_in_loop = State()
    wait_after_pivot = State()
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

    @required_command(text="передаёт снимок кадра в View")
    def draw(self, snapshot: QuicksortSnapshot) -> None: ...

    @required_command(text="генерирует внутренний tick")
    def emit_tick(self) -> None: ...

    @guard(text="стек подмассивов не пуст")
    def has_pending_range(self, ctx: QuicksortContext) -> bool:
        return len(ctx.stack) > 0

    @guard(text="j <= r - 1")
    def in_partition_loop(self, ctx: QuicksortContext) -> bool:
        return ctx.j <= ctx.r - 1

    @guard(text="A[j] <= x")
    def current_le_pivot(self, ctx: QuicksortContext) -> bool:
        assert ctx.pivot is not None
        return ctx.array[ctx.j - 1] <= ctx.pivot

    @action(text="инициализация массива и стека границ (1, n)")
    def initialize(self, ctx: QuicksortContext, request: StartInput) -> None:
        ctx.array = list(request.array)
        ctx.n = len(ctx.array)
        ctx.l = 1
        ctx.r = ctx.n
        ctx.i = 0
        ctx.j = 1
        ctx.pivot = None
        ctx.pivot_pos = None
        ctx.stack = [(1, ctx.n)] if ctx.n > 1 else []
        ctx.fixed_indices = {1} if ctx.n == 1 else set()
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="tick_count += 1")
    def count_tick(self, ctx: QuicksortContext) -> None:
        ctx.tick_count += 1

    @action(text="pop (l, r), x := A[r], i := l - 1, j := l")
    def start_partition(self, ctx: QuicksortContext) -> None:
        l, r = ctx.stack.pop()
        ctx.l = l
        ctx.r = r
        ctx.pivot = ctx.array[r - 1]
        ctx.pivot_pos = None
        ctx.i = l - 1
        ctx.j = l
        ctx.act = StepAction.PARTITION_START
        ctx.step_count += 1
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="i := i + 1, A[i] <-> A[j], j := j + 1, act := SWAP")
    def handle_swap(self, ctx: QuicksortContext) -> None:
        j_cur = ctx.j
        val = ctx.array[j_cur - 1]
        ctx.i += 1
        ctx.array[ctx.i - 1], ctx.array[j_cur - 1] = (
            ctx.array[j_cur - 1],
            ctx.array[ctx.i - 1],
        )
        ctx.compared_index = j_cur
        ctx.compared_value = val
        ctx.swapped_pair = (ctx.i, j_cur)
        ctx.j += 1
        ctx.act = StepAction.SWAP
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="j := j + 1, act := SKIP")
    def handle_skip(self, ctx: QuicksortContext) -> None:
        j_cur = ctx.j
        ctx.compared_index = j_cur
        ctx.compared_value = ctx.array[j_cur - 1]
        ctx.swapped_pair = None
        ctx.j += 1
        ctx.act = StepAction.SKIP
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="p := i + 1, A[p] <-> A[r], push подмассивы")
    def handle_place_pivot(self, ctx: QuicksortContext) -> None:
        p = ctx.i + 1
        r = ctx.r
        l = ctx.l
        ctx.array[p - 1], ctx.array[r - 1] = ctx.array[r - 1], ctx.array[p - 1]
        ctx.pivot_pos = p
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = (p, r)
        ctx.fixed_indices.add(p)

        # Сначала кладём правую часть, затем левую — левая извлечётся первой
        if p + 1 < r:
            ctx.stack.append((p + 1, r))
        elif p + 1 == r:
            ctx.fixed_indices.add(r)

        if l < p - 1:
            ctx.stack.append((l, p - 1))
        elif l == p - 1:
            ctx.fixed_indices.add(l)

        ctx.act = StepAction.PLACE_PIVOT
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="act := END, массив отсортирован")
    def handle_done(self, ctx: QuicksortContext) -> None:
        ctx.fixed_indices = set(range(1, ctx.n + 1))
        ctx.pivot = None
        ctx.pivot_pos = None
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.act = StepAction.END
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.COMPLETED

    @action(text="сброс переменных")
    def reset_context(self, ctx: QuicksortContext) -> None:
        ctx.l = 1
        ctx.r = ctx.n
        ctx.i = 0
        ctx.j = 1
        ctx.pivot = None
        ctx.pivot_pos = None
        ctx.stack.clear()
        ctx.fixed_indices.clear()
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.phase = SnapshotPhase.IDLE

    @action(emit=emit_tick)
    def send_tick(self, ctx: QuicksortContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def send_draw(self, ctx: QuicksortContext, emit: Emit) -> None:
        emit(
            QuicksortSnapshot(
                array=tuple(ctx.array),
                l=ctx.l,
                r=ctx.r,
                i=ctx.i,
                j=ctx.j,
                pivot=ctx.pivot,
                pivot_pos=ctx.pivot_pos,
                stack=tuple(ctx.stack),
                fixed_indices=tuple(sorted(ctx.fixed_indices)),
                act=ctx.act,
                tick_count=ctx.tick_count,
                step_count=ctx.step_count,
                compared_index=ctx.compared_index,
                compared_value=ctx.compared_value,
                swapped_pair=ctx.swapped_pair,
                phase=ctx.phase,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize, send_tick),
        target=stack_check,
    )
    on_stack_next = transition(
        source=stack_check,
        event=tick,
        guard=has_pending_range,
        actions=(count_tick, start_partition, send_draw),
        target=wait_in_loop,
    )
    on_stack_empty = transition(
        source=stack_check,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_done, send_draw),
        target=wait_finish,
    )
    on_wait_loop_continue = transition(
        source=wait_in_loop,
        event=ret_comp,
        actions=(send_tick,),
        target=loop_check,
    )
    on_wait_loop_reset = transition(
        source=wait_in_loop,
        event=reset,
        actions=(reset_context,),
        target=start_state,
    )
    on_loop_continue = transition(
        source=loop_check,
        event=tick,
        guard=in_partition_loop,
        actions=(count_tick, send_tick),
        target=cmp,
    )
    on_loop_end = transition(
        source=loop_check,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_place_pivot, send_draw),
        target=wait_after_pivot,
    )
    on_cmp_swap = transition(
        source=cmp,
        event=tick,
        guard=current_le_pivot,
        actions=(count_tick, handle_swap, send_draw),
        target=wait_in_loop,
    )
    on_cmp_skip = transition(
        source=cmp,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_skip, send_draw),
        target=wait_in_loop,
    )
    on_wait_pivot_continue = transition(
        source=wait_after_pivot,
        event=ret_comp,
        actions=(send_tick,),
        target=stack_check,
    )
    on_wait_pivot_reset = transition(
        source=wait_after_pivot,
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


__all__ = ["QuicksortContext", "QuicksortController"]
