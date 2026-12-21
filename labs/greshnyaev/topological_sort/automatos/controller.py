"""Controller алгоритма 1.8.4: поиск минимума и выдача элементов W."""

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
    AlgorithmPhase,
    CalculationMode,
    StartInput,
    TopologicalSnapshot,
)


@dataclass
class TopologicalControllerContext(AutomatonContext):
    """Переменные n, R, L, W, k, w, m, j, i, u из описания 1.8.4."""

    n: int = 0
    relation: tuple[int, ...] = ()
    initial_order: tuple[int, ...] = ()
    order: list[int] = field(default_factory=list)
    result: list[int] = field(default_factory=list)
    k: int = 0
    w: int = 0
    m: int = 0
    j: int = 0
    i: int = 0
    u: int = 0
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE


class TopologicalController(ControllerAutomaton[TopologicalControllerContext]):
    """Итеративный вариант topo sort: три условия, n² + 3n + 1 tick."""

    idle = State(initial=True)
    outer = State()
    inner = State()
    cmp = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @required_command(text="draw(m, w, W) — передать View очередной выданный элемент")
    def draw(self, snapshot: TopologicalSnapshot) -> None: ...

    @required_command(text="запланировать следующий tick")
    def continue_run(self) -> None: ...

    @guard(text="внешний цикл: k > 0")
    def outer_has_elements(self, ctx: TopologicalControllerContext) -> bool:
        return ctx.k > 0

    @guard(text="внутренний цикл: i <= k")
    def inner_has_positions(self, ctx: TopologicalControllerContext) -> bool:
        return ctx.i <= ctx.k

    @guard(text="u ≺ m: R[(u-1)*n + m] = 1")
    def candidate_is_smaller(self, ctx: TopologicalControllerContext) -> bool:
        return (
            ctx.relation[(ctx.u - 1) * ctx.n + (ctx.m - 1)] == 1
        )

    @guard(text="получен итоговый снимок")
    def phase_completed(self, ctx: TopologicalControllerContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="автоматический режим и вычисление продолжается")
    def automatic_running(self, ctx: TopologicalControllerContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.RUN_TO_COMPLETION
        )

    @action(text="k := n; w := 0; W := []; L := L0")
    def initialize(self, ctx: TopologicalControllerContext, request: StartInput) -> None:
        ctx.n = request.n
        ctx.relation = request.relation
        ctx.initial_order = request.order
        ctx.order = list(request.order)
        ctx.result = [0] * request.n
        ctx.k = request.n
        ctx.w = 0
        ctx.m = ctx.j = ctx.i = ctx.u = 0
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.RUNNING

    @action(emit=continue_run, text="tick после start")
    def schedule_first_tick(self, ctx: TopologicalControllerContext, emit: Emit) -> None:
        emit()

    @action(text="учесть одну проверку условия (один tick)")
    def count_tick(self, ctx: TopologicalControllerContext) -> None:
        ctx.tick_count += 1

    @action(text="m := L[1]; j := 1; i := 1")
    def begin_search(self, ctx: TopologicalControllerContext) -> None:
        ctx.m = ctx.order[0]
        ctx.j = 1
        ctx.i = 1

    @action(text="u := L[i]")
    def read_candidate(self, ctx: TopologicalControllerContext) -> None:
        ctx.u = ctx.order[ctx.i - 1]

    @action(text="m := u; j := i; i := i + 1")
    def accept_candidate(self, ctx: TopologicalControllerContext) -> None:
        ctx.m = ctx.u
        ctx.j = ctx.i
        ctx.i += 1

    @action(text="i := i + 1")
    def next_index(self, ctx: TopologicalControllerContext) -> None:
        ctx.i += 1

    @action(text="w := w + 1; W[w] := m; L[j] := L[k]; k := k - 1")
    def yield_minimum(self, ctx: TopologicalControllerContext) -> None:
        ctx.w += 1
        ctx.result[ctx.w - 1] = ctx.m
        ctx.order[ctx.j - 1] = ctx.order[ctx.k - 1]
        ctx.k -= 1

    @action(text="зафиксировать завершение: k = 0")
    def mark_completed(self, ctx: TopologicalControllerContext) -> None:
        ctx.phase = AlgorithmPhase.COMPLETED

    @action(text="восстановить L, W, k, w и счётчики")
    def reset_progress(self, ctx: TopologicalControllerContext) -> None:
        ctx.order = list(ctx.initial_order)
        ctx.result = [0] * ctx.n
        ctx.k = ctx.n
        ctx.w = 0
        ctx.m = ctx.j = ctx.i = ctx.u = 0
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE

    @action(emit=draw, text="draw(m, w, W)")
    def publish(self, ctx: TopologicalControllerContext, emit: Emit) -> None:
        emit(
            TopologicalSnapshot(
                n=ctx.n,
                relation=ctx.relation,
                initial_order=ctx.initial_order,
                order=tuple(ctx.order),
                result=tuple(ctx.result[: ctx.w]),
                k=ctx.k,
                w=ctx.w,
                m=ctx.m,
                j=ctx.j,
                i=ctx.i,
                u=ctx.u,
                tick_count=ctx.tick_count,
                phase=ctx.phase,
                mode=ctx.mode,
            )
        )

    @action(emit=continue_run, text="tick после ret_comp в автоматическом режиме")
    def schedule_next(self, ctx: TopologicalControllerContext, emit: Emit) -> None:
        emit()

    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, schedule_first_tick),
        target=outer,
    )
    on_outer_true = transition(
        source=outer,
        event=tick,
        guard=outer_has_elements,
        actions=(count_tick, begin_search, schedule_next),
        target=inner,
    )
    on_outer_false = transition(
        source=outer,
        event=tick,
        otherwise=True,
        actions=(count_tick, mark_completed, publish),
        target=wait,
    )
    on_inner_true = transition(
        source=inner,
        event=tick,
        guard=inner_has_positions,
        actions=(count_tick, read_candidate, schedule_next),
        target=cmp,
    )
    on_inner_false = transition(
        source=inner,
        event=tick,
        otherwise=True,
        actions=(count_tick, yield_minimum, publish),
        target=wait,
    )
    on_cmp_true = transition(
        source=cmp,
        event=tick,
        guard=candidate_is_smaller,
        actions=(count_tick, accept_candidate, schedule_next),
        target=inner,
    )
    on_cmp_false = transition(
        source=cmp,
        event=tick,
        otherwise=True,
        actions=(count_tick, next_index, schedule_next),
        target=inner,
    )
    on_ret_completed = transition(
        source=wait,
        event=ret_comp,
        guard=phase_completed,
        target=completed,
    )
    on_ret_automatic = transition(
        source=wait,
        event=ret_comp,
        guard=automatic_running,
        actions=(schedule_next,),
        target=outer,
    )
    on_ret_step = transition(
        source=wait,
        event=ret_comp,
        otherwise=True,
        target=outer,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress,),
        target=idle,
    )
    on_finish = transition(source=completed, event=finish, target=done)


__all__ = ["TopologicalController", "TopologicalControllerContext"]
