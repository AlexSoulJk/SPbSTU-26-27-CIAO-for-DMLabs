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

from ..contracts import StartInput, StirlingPhase, StirlingSnapshot, TicksPresentation


@dataclass
class StirlingContext(AutomatonContext):
    m: int = 0
    n: int = 0
    d: int = 0
    s: int = 0
    i: int = 0
    j: int = 0
    res: int = 0
    ticks: int = 0
    stage: StirlingPhase = StirlingPhase.INIT
    values: list[int] = field(default_factory=list)


class StirlingController(ControllerAutomaton[StirlingContext]):
    start_state = State(initial=True)
    chk_eq = State()
    chk_zero = State()
    chk_gt = State()
    chk_one = State()
    init = State()
    wait_init = State()
    outer = State()
    inner = State()
    branch = State()
    wait_in = State()
    wait_out = State()
    wait_fin = State()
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
    def draw(self, snapshot: StirlingSnapshot) -> None: ...

    @required_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @guard
    def is_eq(self, ctx: StirlingContext) -> bool:
        return ctx.m == ctx.n

    @guard
    def is_zero(self, ctx: StirlingContext) -> bool:
        return ctx.n == 0

    @guard
    def is_gt(self, ctx: StirlingContext) -> bool:
        return ctx.n > ctx.m

    @guard
    def is_one(self, ctx: StirlingContext) -> bool:
        return ctx.n == 1

    @guard
    def has_j(self, ctx: StirlingContext) -> bool:
        return ctx.j <= ctx.d

    @guard
    def has_i(self, ctx: StirlingContext) -> bool:
        return ctx.i <= ctx.s

    @guard
    def diagonal_mode(self, ctx: StirlingContext) -> bool:
        return ctx.d == ctx.n

    @action
    def initialize(self, ctx: StirlingContext, request: StartInput) -> None:
        ctx.m = request.m
        ctx.n = request.n
        ctx.d = 0
        ctx.s = 0
        ctx.i = 0
        ctx.j = 0
        ctx.res = 0
        ctx.ticks = 0
        ctx.values = []

    @action
    def count_tick(self, ctx: StirlingContext) -> None:
        ctx.ticks += 1

    @action
    def set_res_one(self, ctx: StirlingContext) -> None:
        ctx.res = 1

    @action
    def set_res_zero(self, ctx: StirlingContext) -> None:
        ctx.res = 0

    @action
    def prepare_dp(self, ctx: StirlingContext) -> None:
        ctx.d = min(ctx.n, ctx.m - ctx.n + 1)
        ctx.s = max(ctx.n, ctx.m - ctx.n + 1)
        ctx.values = [0] * ctx.d
        ctx.j = 1

    @action
    def init_cell(self, ctx: StirlingContext) -> None:
        ctx.values[ctx.j - 1] = 1

    @action
    def start_outer(self, ctx: StirlingContext) -> None:
        ctx.i = 2

    @action
    def start_inner(self, ctx: StirlingContext) -> None:
        ctx.j = 2

    @action
    def advance_j(self, ctx: StirlingContext) -> None:
        ctx.j += 1

    @action
    def advance_i(self, ctx: StirlingContext) -> None:
        ctx.i += 1

    @action
    def update_diagonal(self, ctx: StirlingContext) -> None:
        idx = ctx.j - 1
        ctx.values[idx] = ctx.values[idx - 1] + ctx.j * ctx.values[idx]

    @action
    def update_column(self, ctx: StirlingContext) -> None:
        idx = ctx.j - 1
        ctx.values[idx] = ctx.values[idx] + ctx.i * ctx.values[idx - 1]

    @action
    def store_final(self, ctx: StirlingContext) -> None:
        ctx.res = ctx.values[ctx.d - 1]

    @action(emit=next_tick)
    def schedule_tick(self, ctx: StirlingContext, emit: Emit) -> None:
        emit()

    @staticmethod
    def _build_snapshot(ctx: StirlingContext, phase: StirlingPhase) -> StirlingSnapshot:
        ctx.stage = phase
        return StirlingSnapshot(
            m=ctx.m,
            n=ctx.n,
            d=ctx.d,
            s=ctx.s,
            i=ctx.i,
            j=ctx.j,
            values=tuple(ctx.values),
            result=ctx.res if phase is StirlingPhase.FINISH else None,
            phase=phase,
            ticks=ctx.ticks,
        )

    @action(emit=draw)
    def publish_init(self, ctx: StirlingContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, StirlingPhase.INIT))

    @action(emit=draw)
    def publish_update(self, ctx: StirlingContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, StirlingPhase.UPDATE))

    @action(emit=draw)
    def publish_outer(self, ctx: StirlingContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, StirlingPhase.OUTER))

    @action(emit=draw)
    def publish_finish(self, ctx: StirlingContext, emit: Emit) -> None:
        emit(self._build_snapshot(ctx, StirlingPhase.FINISH))

    @action(emit=done)
    def notify_done(self, ctx: StirlingContext, emit: Emit) -> None:
        emit(TicksPresentation(ctx.ticks))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=chk_eq)

    eq_true = transition(source=chk_eq, event=tick, guard=is_eq, actions=(count_tick, set_res_one, publish_finish), target=wait_fin)
    eq_false = transition(source=chk_eq, event=tick, otherwise=True, actions=(count_tick, schedule_tick), target=chk_zero)

    zero_true = transition(source=chk_zero, event=tick, guard=is_zero, actions=(count_tick, set_res_zero, publish_finish), target=wait_fin)
    zero_false = transition(source=chk_zero, event=tick, otherwise=True, actions=(count_tick, schedule_tick), target=chk_gt)

    gt_true = transition(source=chk_gt, event=tick, guard=is_gt, actions=(count_tick, set_res_zero, publish_finish), target=wait_fin)
    gt_false = transition(source=chk_gt, event=tick, otherwise=True, actions=(count_tick, schedule_tick), target=chk_one)

    one_true = transition(source=chk_one, event=tick, guard=is_one, actions=(count_tick, set_res_one, publish_finish), target=wait_fin)
    one_false = transition(source=chk_one, event=tick, otherwise=True, actions=(count_tick, prepare_dp, schedule_tick), target=init)

    init_step = transition(source=init, event=tick, guard=has_j, actions=(count_tick, init_cell, publish_init), target=wait_init)
    init_done = transition(source=init, event=tick, otherwise=True, actions=(count_tick, start_outer, schedule_tick), target=outer)
    after_init = transition(source=wait_init, event=ret_comp, actions=(advance_j, schedule_tick), target=init)

    outer_step = transition(source=outer, event=tick, guard=has_i, actions=(count_tick, start_inner, schedule_tick), target=inner)
    outer_done = transition(source=outer, event=tick, otherwise=True, actions=(count_tick, store_final, publish_finish), target=wait_fin)

    inner_step = transition(source=inner, event=tick, guard=has_j, actions=(count_tick, schedule_tick), target=branch)
    inner_done = transition(source=inner, event=tick, otherwise=True, actions=(count_tick, advance_i, publish_outer), target=wait_out)

    branch_diag = transition(source=branch, event=tick, guard=diagonal_mode, actions=(count_tick, update_diagonal, publish_update), target=wait_in)
    branch_col = transition(source=branch, event=tick, otherwise=True, actions=(count_tick, update_column, publish_update), target=wait_in)

    after_in = transition(source=wait_in, event=ret_comp, actions=(advance_j, schedule_tick), target=inner)
    after_out = transition(source=wait_out, event=ret_comp, actions=(schedule_tick,), target=outer)
    after_fin = transition(source=wait_fin, event=ret_comp, actions=(notify_done,), target=finish)
