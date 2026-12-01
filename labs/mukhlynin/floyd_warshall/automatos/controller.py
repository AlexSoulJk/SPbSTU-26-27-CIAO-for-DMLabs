"""Буквальный перенос циклов и условий Controller из отчёта."""

from dataclasses import dataclass, field
from math import inf

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import FloydSnapshot, SnapshotPhase, StartInput


@dataclass
class FloydContext(AutomatonContext):
    weights: tuple[tuple[float, ...], ...] = ()
    distances: list[list[float]] = field(default_factory=list)
    predecessors: list[list[int]] = field(default_factory=list)
    i: int = 1
    j: int = 1
    k: int = 1


class FloydController(ControllerAutomaton[FloydContext]):
    start_state = State(initial=True)
    init_i = State()
    init_j = State()
    wait_init = State()
    outer_i = State()
    outer_j = State()
    inner_k = State()
    wait_step = State()
    check_j = State()
    finish = State(final=True)
    stop = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, snapshot: FloydSnapshot) -> None: ...

    @guard
    def has_i(self, ctx: FloydContext) -> bool:
        return ctx.i <= len(ctx.weights)

    @guard
    def init_infinite(self, ctx: FloydContext) -> bool:
        return ctx.j <= len(ctx.weights) and ctx.weights[ctx.i - 1][ctx.j - 1] == inf

    @guard
    def init_finite(self, ctx: FloydContext) -> bool:
        return ctx.j <= len(ctx.weights) and ctx.weights[ctx.i - 1][ctx.j - 1] != inf

    @guard
    def has_j(self, ctx: FloydContext) -> bool:
        return ctx.j <= len(ctx.weights)

    @staticmethod
    def _relaxable(ctx: FloydContext) -> bool:
        if ctx.k > len(ctx.weights):
            return False
        i, j, k = ctx.i - 1, ctx.j - 1, ctx.k - 1
        return (
            i != j and ctx.distances[j][i] != inf
            and i != k and ctx.distances[i][k] != inf
            and ctx.distances[j][k] > ctx.distances[j][i] + ctx.distances[i][k]
        )

    @guard
    def can_relax(self, ctx: FloydContext) -> bool:
        return self._relaxable(ctx)

    @guard
    def skip_relax(self, ctx: FloydContext) -> bool:
        return ctx.k <= len(ctx.weights) and not self._relaxable(ctx)

    @guard
    def negative_diagonal(self, ctx: FloydContext) -> bool:
        return ctx.j <= len(ctx.weights) and ctx.distances[ctx.j - 1][ctx.j - 1] < 0

    @guard
    def nonnegative_diagonal(self, ctx: FloydContext) -> bool:
        return ctx.j <= len(ctx.weights) and ctx.distances[ctx.j - 1][ctx.j - 1] >= 0

    @action
    def initialize(self, ctx: FloydContext, request: StartInput) -> None:
        ctx.weights = request.weights
        size = len(request.weights)
        ctx.distances = [[inf] * size for _ in range(size)]
        ctx.predecessors = [[0] * size for _ in range(size)]
        ctx.i = 1

    @action
    def reset_j(self, ctx: FloydContext) -> None:
        ctx.j = 1

    @action
    def reset_k(self, ctx: FloydContext) -> None:
        ctx.k = 1

    @action
    def reset_i(self, ctx: FloydContext) -> None:
        ctx.i = 1

    @action
    def advance_i(self, ctx: FloydContext) -> None:
        ctx.i += 1

    @action
    def advance_j(self, ctx: FloydContext) -> None:
        ctx.j += 1

    @action
    def advance_k(self, ctx: FloydContext) -> None:
        ctx.k += 1

    @action
    def copy_infinite(self, ctx: FloydContext) -> None:
        i, j = ctx.i - 1, ctx.j - 1
        ctx.distances[i][j] = ctx.weights[i][j]
        ctx.predecessors[i][j] = 0
        ctx.j += 1

    @action
    def copy_finite(self, ctx: FloydContext) -> None:
        i, j = ctx.i - 1, ctx.j - 1
        ctx.distances[i][j] = ctx.weights[i][j]
        ctx.predecessors[i][j] = ctx.i
        ctx.j += 1

    @action
    def relax(self, ctx: FloydContext) -> None:
        i, j, k = ctx.i - 1, ctx.j - 1, ctx.k - 1
        ctx.distances[j][k] = ctx.distances[j][i] + ctx.distances[i][k]
        ctx.predecessors[j][k] = ctx.predecessors[i][k]

    @action(emit=next_tick)
    def schedule_tick(self, ctx: FloydContext, emit: Emit) -> None:
        emit()

    @staticmethod
    def _snapshot(ctx: FloydContext, phase: SnapshotPhase) -> FloydSnapshot:
        i, j, k = (1, 1, 1) if phase in (SnapshotPhase.INITIAL, SnapshotPhase.FINISHED) else (ctx.i, ctx.j, ctx.k)
        return FloydSnapshot(
            tuple(tuple(row) for row in ctx.distances),
            tuple(tuple(row) for row in ctx.predecessors), i, j, k, phase,
        )

    @action(emit=draw)
    def publish_initial(self, ctx: FloydContext, emit: Emit) -> None:
        emit(self._snapshot(ctx, SnapshotPhase.INITIAL))

    @action(emit=draw)
    def publish_step(self, ctx: FloydContext, emit: Emit) -> None:
        emit(self._snapshot(ctx, SnapshotPhase.STEP))

    @action(emit=draw)
    def publish_final(self, ctx: FloydContext, emit: Emit) -> None:
        emit(self._snapshot(ctx, SnapshotPhase.FINISHED))

    @action(emit=draw)
    def publish_negative_cycle(self, ctx: FloydContext, emit: Emit) -> None:
        emit(self._snapshot(ctx, SnapshotPhase.NEGATIVE_CYCLE))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=init_i)
    init_i_continue = transition(source=init_i, event=tick, guard=has_i, actions=(reset_j, schedule_tick), target=init_j)
    init_i_done = transition(source=init_i, event=tick, otherwise=True, actions=(reset_i, publish_initial), target=wait_init)
    init_j_infinite = transition(source=init_j, event=tick, guard=init_infinite, actions=(copy_infinite, schedule_tick), target=init_j)
    init_j_finite = transition(source=init_j, event=tick, guard=init_finite, actions=(copy_finite, schedule_tick), target=init_j)
    init_j_done = transition(source=init_j, event=tick, otherwise=True, actions=(advance_i, schedule_tick), target=init_i)
    after_initial = transition(source=wait_init, event=ret_comp, actions=(schedule_tick,), target=outer_i)
    outer_i_continue = transition(source=outer_i, event=tick, guard=has_i, actions=(reset_j, schedule_tick), target=outer_j)
    outer_i_done = transition(source=outer_i, event=tick, otherwise=True, actions=(publish_final,), target=finish)
    outer_j_continue = transition(source=outer_j, event=tick, guard=has_j, actions=(reset_k, schedule_tick), target=inner_k)
    outer_j_done = transition(source=outer_j, event=tick, otherwise=True, actions=(reset_j, schedule_tick), target=check_j)
    inner_k_relax = transition(source=inner_k, event=tick, guard=can_relax, actions=(relax, publish_step), target=wait_step)
    inner_k_skip = transition(source=inner_k, event=tick, guard=skip_relax, actions=(publish_step,), target=wait_step)
    inner_k_done = transition(source=inner_k, event=tick, otherwise=True, actions=(advance_j, schedule_tick), target=outer_j)
    after_step = transition(source=wait_step, event=ret_comp, actions=(advance_k, schedule_tick), target=inner_k)
    negative_cycle = transition(source=check_j, event=tick, guard=negative_diagonal, actions=(publish_negative_cycle,), target=stop)
    check_j_continue = transition(source=check_j, event=tick, guard=nonnegative_diagonal, actions=(advance_j, schedule_tick), target=check_j)
    check_j_done = transition(source=check_j, event=tick, otherwise=True, actions=(advance_i, schedule_tick), target=outer_i)
