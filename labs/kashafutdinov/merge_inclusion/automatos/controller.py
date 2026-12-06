"""Автомат Controller алгоритма «Слияние: включение» (A ⊆ B)."""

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

from ..contracts import InclusionSnapshot, SnapshotPhase, StartInput, StepAction


@dataclass
class InclusionContext(AutomatonContext):
    """Переменные модели Controller из отчёта (1-индексация для pa и pb)."""

    list_a: list[int] = field(default_factory=list)
    list_b: list[int] = field(default_factory=list)
    m: int = 0
    k: int = 0
    pa: int = 1
    pb: int = 1
    res: int = -1
    act: StepAction = StepAction.INIT
    tick_count: int = 0
    step_count: int = 0
    compared_a_index: int | None = None
    compared_b_index: int | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class InclusionController(ControllerAutomaton[InclusionContext]):
    """Проверяет включение A ⊆ B одним проходом слияния (по отчёту)."""

    start_state = State(initial=True)
    while_check = State()
    cmp = State()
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

    @required_command(text="передаёт снимок кадра в View")
    def draw(self, snapshot: InclusionSnapshot) -> None: ...

    @required_command(text="генерирует внутренний tick")
    def emit_tick(self) -> None: ...

    @guard(text="pa <= m & pb <= k")
    def both_active(self, ctx: InclusionContext) -> bool:
        return ctx.pa <= ctx.m and ctx.pb <= ctx.k

    @guard(text="A[pa] < B[pb]")
    def a_less_b(self, ctx: InclusionContext) -> bool:
        return ctx.list_a[ctx.pa - 1] < ctx.list_b[ctx.pb - 1]

    @guard(text="A[pa] > B[pb]")
    def a_greater_b(self, ctx: InclusionContext) -> bool:
        return ctx.list_a[ctx.pa - 1] > ctx.list_b[ctx.pb - 1]

    @action(text="pa := 1, pb := 1, res := -1")
    def initialize(self, ctx: InclusionContext, request: StartInput) -> None:
        ctx.list_a = list(request.list_a)
        ctx.list_b = list(request.list_b)
        ctx.m = len(ctx.list_a)
        ctx.k = len(ctx.list_b)
        ctx.pa = 1
        ctx.pb = 1
        ctx.res = -1
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="tick_count += 1")
    def count_tick(self, ctx: InclusionContext) -> None:
        ctx.tick_count += 1

    @action(text="res := (pa > m), act := END")
    def handle_loop_end(self, ctx: InclusionContext) -> None:
        ctx.res = 1 if ctx.pa > ctx.m else 0
        ctx.act = StepAction.END
        ctx.step_count += 1
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.phase = SnapshotPhase.COMPLETED

    @action(text="res := 0, act := MISS")
    def handle_miss(self, ctx: InclusionContext) -> None:
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.res = 0
        ctx.act = StepAction.MISS
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.COMPLETED

    @action(text="pb := pb + 1, act := SKIP")
    def handle_skip(self, ctx: InclusionContext) -> None:
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.pb += 1
        ctx.act = StepAction.SKIP
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="pa := pa + 1, pb := pb + 1, act := MATCH")
    def handle_match(self, ctx: InclusionContext) -> None:
        ctx.compared_a_index = ctx.pa
        ctx.compared_b_index = ctx.pb
        ctx.pa += 1
        ctx.pb += 1
        ctx.act = StepAction.MATCH
        ctx.step_count += 1
        ctx.phase = SnapshotPhase.RUNNING

    @action(text="сброс переменных")
    def reset_context(self, ctx: InclusionContext) -> None:
        ctx.pa = 1
        ctx.pb = 1
        ctx.res = -1
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.phase = SnapshotPhase.IDLE

    @action(emit=emit_tick)
    def send_tick(self, ctx: InclusionContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def send_draw(self, ctx: InclusionContext, emit: Emit) -> None:
        emit(
            InclusionSnapshot(
                list_a=tuple(ctx.list_a),
                list_b=tuple(ctx.list_b),
                pa=ctx.pa,
                pb=ctx.pb,
                act=ctx.act,
                res=ctx.res,
                tick_count=ctx.tick_count,
                step_count=ctx.step_count,
                compared_a_index=ctx.compared_a_index,
                compared_b_index=ctx.compared_b_index,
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
    on_while_end = transition(
        source=while_check,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_loop_end, send_draw),
        target=wait_finish,
    )
    on_cmp_miss = transition(
        source=cmp,
        event=tick,
        guard=a_less_b,
        actions=(count_tick, handle_miss, send_draw),
        target=wait_finish,
    )
    on_cmp_skip = transition(
        source=cmp,
        event=tick,
        guard=a_greater_b,
        actions=(count_tick, handle_skip, send_draw),
        target=wait,
    )
    on_cmp_match = transition(
        source=cmp,
        event=tick,
        otherwise=True,
        actions=(count_tick, handle_match, send_draw),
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


__all__ = ["InclusionContext", "InclusionController"]
