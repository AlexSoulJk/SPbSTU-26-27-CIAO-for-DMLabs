"""Автомат Controller алгоритма «Слияние: объединение» (C = A ∪ B)."""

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

from ..contracts import SnapshotPhase, StartInput, StepAction, UnionSnapshot


@dataclass
class UnionContext(AutomatonContext):
    """Переменные модели Controller из отчёта (1-индексация для pa, pb, q)."""

    list_a: list[int] = field(default_factory=list)
    list_b: list[int] = field(default_factory=list)
    list_c: list[int] = field(default_factory=list)
    m: int = 0
    k: int = 0
    pa: int = 1
    pb: int = 1
    q: int = 0
    act: StepAction = StepAction.INIT
    tick_count: int = 0
    step_count: int = 0
    compared_a_index: int | None = None
    compared_b_index: int | None = None
    added_value: int | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class UnionController(ControllerAutomaton[UnionContext]):
    """Строит упорядоченное объединение C = A ∪ B за один проход (по отчёту)."""

    start_state = State(initial=True)
    while_check = State()
    cmp = State()
    wait = State()
    tail = State()
    wait2 = State()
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
    def draw(self, snapshot: UnionSnapshot) -> None: ...

    @required_command(text="генерирует внутренний tick")
    def emit_tick(self) -> None: ...

    @guard(text="pa <= m & pb <= k")
    def both_active(self, ctx: UnionContext) -> bool:
        return ctx.pa <= ctx.m and ctx.pb <= ctx.k

    @guard(text="A[pa] < B[pb]")
    def a_less_b(self, ctx: UnionContext) -> bool:
        return ctx.list_a[ctx.pa - 1] < ctx.list_b[ctx.pb - 1]

    @guard(text="A[pa] > B[pb]")
    def a_greater_b(self, ctx: UnionContext) -> bool:
        return ctx.list_a[ctx.pa - 1] > ctx.list_b[ctx.pb - 1]

    @guard(text="pa <= m")
    def has_tail_a(self, ctx: UnionContext) -> bool:
        return ctx.pa <= ctx.m

    @guard(text="pb <= k")
    def has_tail_b(self, ctx: UnionContext) -> bool:
        return ctx.pb <= ctx.k

    @action(text="pa := 1, pb := 1, q := 0")
    def initialize(self, ctx: UnionContext, request: StartInput) -> None:
        ctx.list_a = list(request.list_a)
        ctx.list_b = list(request.list_b)
        ctx.list_c = []
        ctx.m = len(ctx.list_a)
        ctx.k = len(ctx.list_b)
        ctx.pa = 1
        ctx.pb = 1
        ctx.q = 0
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.added_value = None
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="tick_count += 1")
    def count_tick(self, ctx: UnionContext) -> None:
        ctx.tick_count += 1

    @action(text="q += 1, C[q] := A[pa], pa += 1, act := FROM_A")
    def take_from_a(self, ctx: UnionContext) -> None:
        val = ctx.list_a[ctx.pa - 1]
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.added_value = val
        ctx.q += 1
        ctx.list_c.append(val)
        ctx.pa += 1
        ctx.act = StepAction.FROM_A
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="q += 1, C[q] := B[pb], pb += 1, act := FROM_B")
    def take_from_b(self, ctx: UnionContext) -> None:
        val = ctx.list_b[ctx.pb - 1]
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.added_value = val
        ctx.q += 1
        ctx.list_c.append(val)
        ctx.pb += 1
        ctx.act = StepAction.FROM_B
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="q += 1, C[q] := A[pa], pa += 1, pb += 1, act := BOTH")
    def take_both(self, ctx: UnionContext) -> None:
        val = ctx.list_a[ctx.pa - 1]
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.added_value = val
        ctx.q += 1
        ctx.list_c.append(val)
        ctx.pa += 1
        ctx.pb += 1
        ctx.act = StepAction.BOTH
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="q += 1, C[q] := A[pa], pa += 1, act := TAIL_A")
    def take_tail_a(self, ctx: UnionContext) -> None:
        val = ctx.list_a[ctx.pa - 1]
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = None
        ctx.added_value = val
        ctx.q += 1
        ctx.list_c.append(val)
        ctx.pa += 1
        ctx.act = StepAction.TAIL_A
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="q += 1, C[q] := B[pb], pb += 1, act := TAIL_B")
    def take_tail_b(self, ctx: UnionContext) -> None:
        val = ctx.list_b[ctx.pb - 1]
        ctx.compared_a_index = None
        ctx.compared_b_index = ctx.pb
        ctx.added_value = val
        ctx.q += 1
        ctx.list_c.append(val)
        ctx.pb += 1
        ctx.act = StepAction.TAIL_B
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="act := END")
    def handle_end(self, ctx: UnionContext) -> None:
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.added_value = None
        ctx.act = StepAction.END
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.COMPLETED

    @action(text="сброс переменных")
    def reset_context(self, ctx: UnionContext) -> None:
        ctx.list_c = []
        ctx.pa = 1
        ctx.pb = 1
        ctx.q = 0
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.added_value = None
        ctx.phase = SnapshotPhase.IDLE

    @action(emit=emit_tick)
    def send_tick(self, ctx: UnionContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def send_draw(self, ctx: UnionContext, emit: Emit) -> None:
        emit(
            UnionSnapshot(
                list_a=tuple(ctx.list_a),
                list_b=tuple(ctx.list_b),
                list_c=tuple(ctx.list_c),
                pa=ctx.pa,
                pb=ctx.pb,
                q=ctx.q,
                act=ctx.act,
                tick_count=ctx.tick_count,
                step_count=ctx.step_count,
                compared_a_index=ctx.compared_a_index,
                compared_b_index=ctx.compared_b_index,
                added_value=ctx.added_value,
                phase=ctx.phase,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize, send_tick),
        target=while_check,
    )
    on_while_continue = transition(
        source=while_check,
        event=tick,
        guard=both_active,
        actions=(count_tick, send_tick),
        target=cmp,
    )
    on_while_to_tail = transition(
        source=while_check,
        event=tick,
        otherwise=True,
        actions=(count_tick, send_tick),
        target=tail,
    )
    on_cmp_from_a = transition(
        source=cmp,
        event=tick,
        guard=a_less_b,
        actions=(count_tick, take_from_a, send_draw),
        target=wait,
    )
    on_cmp_from_b = transition(
        source=cmp,
        event=tick,
        guard=a_greater_b,
        actions=(count_tick, take_from_b, send_draw),
        target=wait,
    )
    on_cmp_both = transition(
        source=cmp,
        event=tick,
        otherwise=True,
        actions=(count_tick, take_both, send_draw),
        target=wait,
    )
    on_wait_continue = transition(
        source=wait,
        event=ret_comp,
        actions=(send_tick,),
        target=while_check,
    )
    on_wait_reset = transition(
        source=wait,
        event=reset,
        actions=(reset_context,),
        target=start_state,
    )
    on_tail_a = transition(
        source=tail,
        event=tick,
        guard=has_tail_a,
        actions=(count_tick, take_tail_a, send_draw),
        target=wait2,
    )
    on_tail_b = transition(
        source=tail,
        event=tick,
        guard=has_tail_b,
        actions=(count_tick, take_tail_b, send_draw),
        target=wait2,
    )
    on_tail_end = transition(
        source=tail,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_end, send_draw),
        target=wait_finish,
    )
    on_wait2_continue = transition(
        source=wait2,
        event=ret_comp,
        actions=(send_tick,),
        target=tail,
    )
    on_wait2_reset = transition(
        source=wait2,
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


__all__ = ["UnionContext", "UnionController"]
