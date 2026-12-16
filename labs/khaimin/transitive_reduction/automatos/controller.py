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

from ..contracts import ReductionPhase, ReductionSnapshot, StartInput, TicksPresentation


@dataclass
class TransRedContext(AutomatonContext):
    n: int = 0
    i: int = 1
    j: int = 1
    k: int = 1
    ticks: int = 0
    stage: ReductionPhase = ReductionPhase.COPY
    a: tuple[tuple[int, ...], ...] = ()
    c: list[list[int]] = field(default_factory=list)
    alt: list[list[int]] = field(default_factory=list)
    r: list[list[int]] = field(default_factory=list)


class TransRedController(ControllerAutomaton[TransRedContext]):
    start_state = State(initial=True)
    copy_row = State()
    copy_col = State()
    wait_copy = State()
    war_k = State()
    war_i = State()
    war_j = State()
    wait_war = State()
    alt_row = State()
    alt_col = State()
    alt_k = State()
    wait_alt = State()
    res_row = State()
    res_col = State()
    wait_res = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, snapshot: ReductionSnapshot) -> None: ...

    @required_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @guard
    def has_i(self, ctx: TransRedContext) -> bool:
        return ctx.i <= ctx.n

    @guard
    def has_j(self, ctx: TransRedContext) -> bool:
        return ctx.j <= ctx.n

    @guard
    def has_k(self, ctx: TransRedContext) -> bool:
        return ctx.k <= ctx.n

    @action
    def initialize(self, ctx: TransRedContext, request: StartInput) -> None:
        ctx.a = request.adjacency
        ctx.n = len(request.adjacency)
        ctx.c = [[0] * ctx.n for _ in range(ctx.n)]
        ctx.alt = [[0] * ctx.n for _ in range(ctx.n)]
        ctx.r = [[0] * ctx.n for _ in range(ctx.n)]
        ctx.i = 1
        ctx.j = 1
        ctx.k = 1
        ctx.ticks = 0
        ctx.stage = ReductionPhase.COPY

    @action
    def count_tick(self, ctx: TransRedContext) -> None:
        ctx.ticks += 1

    @action
    def reset_i(self, ctx: TransRedContext) -> None:
        ctx.i = 1

    @action
    def reset_j(self, ctx: TransRedContext) -> None:
        ctx.j = 1

    @action
    def reset_k(self, ctx: TransRedContext) -> None:
        ctx.k = 1

    @action
    def advance_i(self, ctx: TransRedContext) -> None:
        ctx.i += 1

    @action
    def advance_j(self, ctx: TransRedContext) -> None:
        ctx.j += 1

    @action
    def advance_k(self, ctx: TransRedContext) -> None:
        ctx.k += 1

    @action
    def copy_cell(self, ctx: TransRedContext) -> None:
        i, j = ctx.i - 1, ctx.j - 1
        ctx.c[i][j] = ctx.a[i][j]
        ctx.j += 1

    @action
    def warshall_cell(self, ctx: TransRedContext) -> None:
        i, j, k = ctx.i - 1, ctx.j - 1, ctx.k - 1
        ctx.c[i][j] = 1 if (ctx.c[i][j] or (ctx.c[i][k] and ctx.c[k][j])) else 0
        ctx.j += 1

    @action
    def init_alt_cell(self, ctx: TransRedContext) -> None:
        ctx.alt[ctx.i - 1][ctx.j - 1] = 0
        ctx.k = 1

    @action
    def alt_cell_step(self, ctx: TransRedContext) -> None:
        i, j, k = ctx.i - 1, ctx.j - 1, ctx.k - 1
        ctx.alt[i][j] = 1 if (ctx.alt[i][j] or (ctx.a[i][k] and ctx.c[k][j])) else 0
        ctx.k += 1

    @action
    def result_cell(self, ctx: TransRedContext) -> None:
        i, j = ctx.i - 1, ctx.j - 1
        ctx.r[i][j] = 1 if (ctx.a[i][j] and not ctx.alt[i][j]) else 0
        ctx.j += 1

    @action(emit=next_tick)
    def schedule_tick(self, ctx: TransRedContext, emit: Emit) -> None:
        emit()

    @staticmethod
    def _build_snapshot(ctx: TransRedContext, phase: ReductionPhase) -> ReductionSnapshot:
        ctx.stage = phase
        return ReductionSnapshot(
            adjacency=ctx.a,
            closure=tuple(tuple(row) for row in ctx.c),
            reach2=tuple(tuple(row) for row in ctx.alt),
            reduction=tuple(tuple(row) for row in ctx.r),
            phase=phase,
            i=ctx.i,
            k=ctx.k,
            ticks=ctx.ticks,
        )

    @action(emit=draw)
    def publish_copy(self, ctx: TransRedContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, ReductionPhase.COPY))

    @action(emit=draw)
    def publish_closure(self, ctx: TransRedContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, ReductionPhase.CLOSURE))

    @action(emit=draw)
    def publish_reach2(self, ctx: TransRedContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, ReductionPhase.REACH2))

    @action(emit=draw)
    def publish_result(self, ctx: TransRedContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, ReductionPhase.RESULT))

    @action(emit=done)
    def notify_done(self, ctx: TransRedContext, emit: Emit) -> None:
        emit(TicksPresentation(ctx.ticks))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=copy_row)

    copy_row_step = transition(source=copy_row, event=tick, guard=has_i, actions=(count_tick, reset_j, schedule_tick), target=copy_col)
    copy_row_done = transition(source=copy_row, event=tick, otherwise=True, actions=(count_tick, reset_k, schedule_tick), target=war_k)
    copy_col_step = transition(source=copy_col, event=tick, guard=has_j, actions=(count_tick, copy_cell, schedule_tick), target=copy_col)
    copy_col_done = transition(source=copy_col, event=tick, otherwise=True, actions=(count_tick, publish_copy), target=wait_copy)
    after_copy = transition(source=wait_copy, event=ret_comp, actions=(advance_i, schedule_tick), target=copy_row)

    war_k_step = transition(source=war_k, event=tick, guard=has_k, actions=(count_tick, reset_i, schedule_tick), target=war_i)
    war_k_done = transition(source=war_k, event=tick, otherwise=True, actions=(count_tick, reset_i, schedule_tick), target=alt_row)
    war_i_step = transition(source=war_i, event=tick, guard=has_i, actions=(count_tick, reset_j, schedule_tick), target=war_j)
    war_i_done = transition(source=war_i, event=tick, otherwise=True, actions=(count_tick, publish_closure), target=wait_war)
    war_j_step = transition(source=war_j, event=tick, guard=has_j, actions=(count_tick, warshall_cell, schedule_tick), target=war_j)
    war_j_done = transition(source=war_j, event=tick, otherwise=True, actions=(count_tick, advance_i, schedule_tick), target=war_i)
    after_war = transition(source=wait_war, event=ret_comp, actions=(advance_k, schedule_tick), target=war_k)

    alt_row_step = transition(source=alt_row, event=tick, guard=has_i, actions=(count_tick, reset_j, schedule_tick), target=alt_col)
    alt_row_done = transition(source=alt_row, event=tick, otherwise=True, actions=(count_tick, reset_i, schedule_tick), target=res_row)
    alt_col_step = transition(source=alt_col, event=tick, guard=has_j, actions=(count_tick, init_alt_cell, schedule_tick), target=alt_k)
    alt_col_done = transition(source=alt_col, event=tick, otherwise=True, actions=(count_tick, publish_reach2), target=wait_alt)
    alt_k_step = transition(source=alt_k, event=tick, guard=has_k, actions=(count_tick, alt_cell_step, schedule_tick), target=alt_k)
    alt_k_done = transition(source=alt_k, event=tick, otherwise=True, actions=(count_tick, advance_j, schedule_tick), target=alt_col)
    after_alt = transition(source=wait_alt, event=ret_comp, actions=(advance_i, schedule_tick), target=alt_row)

    res_row_step = transition(source=res_row, event=tick, guard=has_i, actions=(count_tick, reset_j, schedule_tick), target=res_col)
    res_row_done = transition(source=res_row, event=tick, otherwise=True, actions=(count_tick, notify_done), target=finish)
    res_col_step = transition(source=res_col, event=tick, guard=has_j, actions=(count_tick, result_cell, schedule_tick), target=res_col)
    res_col_done = transition(source=res_col, event=tick, otherwise=True, actions=(count_tick, publish_result), target=wait_res)
    after_res = transition(source=wait_res, event=ret_comp, actions=(advance_i, schedule_tick), target=res_row)
