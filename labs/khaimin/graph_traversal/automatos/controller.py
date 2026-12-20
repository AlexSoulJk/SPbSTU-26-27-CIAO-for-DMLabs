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

from ..contracts import StartInput, TicksPresentation, TraversalMode, TraversalSnapshot


@dataclass
class TraversalContext(AutomatonContext):
    p: int = 0
    v: int = 1
    adj: tuple[int, ...] = ()
    first: tuple[int, ...] = ()
    edges: tuple[tuple[int, int], ...] = ()
    directed: bool = False
    mode: TraversalMode = TraversalMode.BFS
    x: list[int] = field(default_factory=list)
    t: list[int] = field(default_factory=list)
    order: list[int] = field(default_factory=list)
    l: int = 1
    r: int = 1
    u: int = 0
    w: int = 0
    i: int = 1
    k: int = 1
    ticks: int = 0


class TraversalController(ControllerAutomaton[TraversalContext]):
    start_state = State(initial=True)
    init_for = State()
    wait = State()
    neigh = State()
    check = State()
    until = State()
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
    def draw(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command
    def done(self, ticks: TicksPresentation) -> None: ...

    @guard
    def has_init_vertex(self, ctx: TraversalContext) -> bool:
        return ctx.i <= ctx.p

    @guard
    def has_neighbor(self, ctx: TraversalContext) -> bool:
        return ctx.k < ctx.first[ctx.u]

    @guard
    def neighbor_unmarked(self, ctx: TraversalContext) -> bool:
        return ctx.x[ctx.w - 1] == 0

    @guard
    def buffer_nonempty(self, ctx: TraversalContext) -> bool:
        return ctx.l < ctx.r

    @staticmethod
    def _extract_next(ctx: TraversalContext) -> None:
        if ctx.mode is TraversalMode.BFS:
            ctx.u = ctx.t[ctx.l - 1]
            ctx.l += 1
        else:
            ctx.r -= 1
            ctx.u = ctx.t[ctx.r - 1]
        ctx.order.append(ctx.u)

    @action
    def initialize(self, ctx: TraversalContext, request: StartInput) -> None:
        ctx.p = request.p
        ctx.v = request.v
        ctx.adj = request.adj
        ctx.first = request.first
        ctx.edges = request.edges
        ctx.directed = request.directed
        ctx.mode = request.mode
        ctx.x = [0] * ctx.p
        ctx.t = [0] * ctx.p
        ctx.order = []
        ctx.i = 1
        ctx.l = 1
        ctx.r = 1
        ctx.u = 0
        ctx.w = 0
        ctx.k = 1
        ctx.ticks = 0

    @action
    def count_tick(self, ctx: TraversalContext) -> None:
        ctx.ticks += 1

    @action
    def clear_mark(self, ctx: TraversalContext) -> None:
        ctx.x[ctx.i - 1] = 0
        ctx.i += 1

    @action
    def seed_and_extract(self, ctx: TraversalContext) -> None:
        ctx.t[ctx.r - 1] = ctx.v
        ctx.r += 1
        ctx.x[ctx.v - 1] = 1
        self._extract_next(ctx)

    @action
    def start_neighbors(self, ctx: TraversalContext) -> None:
        ctx.k = ctx.first[ctx.u - 1]

    @action
    def pick_neighbor(self, ctx: TraversalContext) -> None:
        ctx.w = ctx.adj[ctx.k - 1]
        ctx.k += 1

    @action
    def push_neighbor(self, ctx: TraversalContext) -> None:
        ctx.t[ctx.r - 1] = ctx.w
        ctx.r += 1
        ctx.x[ctx.w - 1] = 1

    @action
    def pop_vertex(self, ctx: TraversalContext) -> None:
        self._extract_next(ctx)

    @action(emit=next_tick)
    def schedule_tick(self, ctx: TraversalContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: TraversalContext, emit: Emit) -> None:
        active_slice = tuple(ctx.t[ctx.l - 1 : ctx.r - 1])
        emit(
            TraversalSnapshot(
                p=ctx.p,
                edges=ctx.edges,
                directed=ctx.directed,
                mode=ctx.mode,
                u=ctx.u,
                buffer=active_slice,
                l=ctx.l,
                r=ctx.r,
                marks=tuple(ctx.x),
                order=tuple(ctx.order),
                ticks=ctx.ticks,
            )
        )

    @action(emit=done)
    def notify_done(self, ctx: TraversalContext, emit: Emit) -> None:
        emit(TicksPresentation(ctx.ticks))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=init_for)

    init_step = transition(source=init_for, event=tick, guard=has_init_vertex, actions=(count_tick, clear_mark, schedule_tick), target=init_for)
    init_done = transition(source=init_for, event=tick, otherwise=True, actions=(count_tick, seed_and_extract, publish), target=wait)

    after_draw = transition(source=wait, event=ret_comp, actions=(start_neighbors, schedule_tick), target=neigh)

    neigh_step = transition(source=neigh, event=tick, guard=has_neighbor, actions=(count_tick, pick_neighbor, schedule_tick), target=check)
    neigh_done = transition(source=neigh, event=tick, otherwise=True, actions=(count_tick, schedule_tick), target=until)

    check_unmarked = transition(source=check, event=tick, guard=neighbor_unmarked, actions=(count_tick, push_neighbor, schedule_tick), target=neigh)
    check_marked = transition(source=check, event=tick, otherwise=True, actions=(count_tick, schedule_tick), target=neigh)

    until_more = transition(source=until, event=tick, guard=buffer_nonempty, actions=(count_tick, pop_vertex, publish), target=wait)
    until_empty = transition(source=until, event=tick, otherwise=True, actions=(count_tick, notify_done), target=finish)
