"""Controller слияния (объединение): автомат из рис. 2 отчёта.

Соответствие нотации отчёта: состояние ``start`` называется ``idle`` (имя
``start`` занято командой), ``while`` — ``loop`` (``while`` — ключевое слово
Python), ``tick`` как эффект называется ``emit_tick`` (одно имя не может быть
и provided-, и required-операцией). Массивы A, B, C — списки Python, но
индексы в нотации 1-based, поэтому ``A[pa]`` здесь это ``a[pa - 1]``.
"""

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

from ..contracts import MergeSnapshot, StartInput, StepKind


@dataclass
class ControllerContext(AutomatonContext):
    """Переменные отчёта: A, B, C, m, k, pa, pb, q, act."""

    a: list[int] = field(default_factory=list)
    b: list[int] = field(default_factory=list)
    c: list[int] = field(default_factory=list)
    m: int = 0
    k: int = 0
    pa: int = 1
    pb: int = 1
    q: int = 0
    act: StepKind = StepKind.INIT


class Controller(ControllerAutomaton[ControllerContext]):
    """Строит C = A ∪ B: один элемент в C на каждый draw."""

    idle = State(initial=True)
    loop = State()
    cmp = State()
    wait = State()
    tail = State()
    wait2 = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(A, B, C, pa, pb, q, act)")
    def draw(self, snapshot: MergeSnapshot) -> None: ...

    @guard(text="pa <= m & pb <= k")
    def both_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.pa <= ctx.m and ctx.pb <= ctx.k

    @guard(text="A[pa] < B[pb]")
    def a_less(self, ctx: ControllerContext) -> bool:
        return ctx.a[ctx.pa - 1] < ctx.b[ctx.pb - 1]

    @guard(text="A[pa] > B[pb]")
    def a_greater(self, ctx: ControllerContext) -> bool:
        return ctx.a[ctx.pa - 1] > ctx.b[ctx.pb - 1]

    @guard(text="pa <= m")
    def a_left(self, ctx: ControllerContext) -> bool:
        return ctx.pa <= ctx.m

    @guard(text="pb <= k")
    def b_left(self, ctx: ControllerContext) -> bool:
        return ctx.pb <= ctx.k

    @action(text="pa := 1, pb := 1, q := 0")
    def init_lists(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.a = list(request.a)
        ctx.b = list(request.b)
        ctx.c = []
        ctx.m = len(ctx.a)
        ctx.k = len(ctx.b)
        ctx.pa = ctx.pb = 1
        ctx.q = 0
        ctx.act = StepKind.INIT

    @action(text="q := q + 1, C[q] := A[pa], pa := pa + 1, act := FROM_A")
    def take_a(self, ctx: ControllerContext) -> None:
        ctx.q += 1
        ctx.c.append(ctx.a[ctx.pa - 1])
        ctx.pa += 1
        ctx.act = StepKind.FROM_A

    @action(text="q := q + 1, C[q] := B[pb], pb := pb + 1, act := FROM_B")
    def take_b(self, ctx: ControllerContext) -> None:
        ctx.q += 1
        ctx.c.append(ctx.b[ctx.pb - 1])
        ctx.pb += 1
        ctx.act = StepKind.FROM_B

    @action(text="q := q + 1, C[q] := A[pa], pa := pa + 1, pb := pb + 1, act := BOTH")
    def take_both(self, ctx: ControllerContext) -> None:
        ctx.q += 1
        ctx.c.append(ctx.a[ctx.pa - 1])
        ctx.pa += 1
        ctx.pb += 1
        ctx.act = StepKind.BOTH

    @action(text="q := q + 1, C[q] := A[pa], pa := pa + 1, act := TAIL_A")
    def take_tail_a(self, ctx: ControllerContext) -> None:
        ctx.q += 1
        ctx.c.append(ctx.a[ctx.pa - 1])
        ctx.pa += 1
        ctx.act = StepKind.TAIL_A

    @action(text="q := q + 1, C[q] := B[pb], pb := pb + 1, act := TAIL_B")
    def take_tail_b(self, ctx: ControllerContext) -> None:
        ctx.q += 1
        ctx.c.append(ctx.b[ctx.pb - 1])
        ctx.pb += 1
        ctx.act = StepKind.TAIL_B

    @action(text="act := END")
    def end_work(self, ctx: ControllerContext) -> None:
        ctx.act = StepKind.END

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            MergeSnapshot(
                tuple(ctx.a),
                tuple(ctx.b),
                tuple(ctx.c),
                ctx.pa,
                ctx.pb,
                ctx.q,
                ctx.act,
            )
        )

    on_start = transition(
        source=idle,
        event=start,
        actions=(init_lists, schedule_tick),
        target=loop,
    )
    on_loop_step = transition(
        source=loop,
        event=tick,
        guard=both_in_range,
        actions=(schedule_tick,),
        target=cmp,
    )
    on_loop_exit = transition(
        source=loop,
        event=tick,
        otherwise=True,
        actions=(schedule_tick,),
        target=tail,
    )
    on_cmp_from_a = transition(
        source=cmp,
        event=tick,
        guard=a_less,
        actions=(take_a, publish_step),
        target=wait,
    )
    on_cmp_from_b = transition(
        source=cmp,
        event=tick,
        guard=a_greater,
        actions=(take_b, publish_step),
        target=wait,
    )
    on_cmp_both = transition(
        source=cmp,
        event=tick,
        otherwise=True,
        actions=(take_both, publish_step),
        target=wait,
    )
    on_wait = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=loop,
    )
    on_tail_a = transition(
        source=tail,
        event=tick,
        guard=a_left,
        actions=(take_tail_a, publish_step),
        target=wait2,
    )
    on_tail_b = transition(
        source=tail,
        event=tick,
        guard=b_left,
        actions=(take_tail_b, publish_step),
        target=wait2,
    )
    on_tail_end = transition(
        source=tail,
        event=tick,
        otherwise=True,
        actions=(end_work, publish_step),
        target=finish,
    )
    on_wait2 = transition(
        source=wait2,
        event=ret_comp,
        actions=(schedule_tick,),
        target=tail,
    )
    on_reset_wait = transition(source=wait, event=reset, target=idle)
    on_reset_wait2 = transition(source=wait2, event=reset, target=idle)
    on_reset_finished = transition(source=finish, event=reset, target=idle)


__all__ = ["Controller", "ControllerContext"]
