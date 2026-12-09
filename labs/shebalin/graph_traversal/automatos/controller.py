"""Перенос обхода с очередью или стеком в Controller CIAO."""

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

from ..contracts import GraphSnapshot, StartInput, TraversalMode


@dataclass
class TraversalContext(AutomatonContext):
    request: StartInput | None = None
    adj: tuple[int, ...] = ()
    first: tuple[int, ...] = ()
    x: list[bool] = field(default_factory=list)
    frontier: list[int] = field(default_factory=list)
    order: list[int] = field(default_factory=list)
    tree_edges: list[tuple[int, int]] = field(default_factory=list)
    i: int = 1
    l: int = 1
    r: int = 1
    u: int = 0
    k: int = 0
    w: int = 0

    def snapshot(self, *, finished: bool) -> GraphSnapshot:
        assert self.request is not None
        return GraphSnapshot(
            request=self.request,
            current=None if finished else self.u,
            frontier=tuple(self.frontier[self.l:self.r]),
            marks=tuple(self.x[1:]),
            order=tuple(self.order),
            tree_edges=tuple(self.tree_edges),
            finished=finished,
        )


class TraversalController(ControllerAutomaton[TraversalContext]):
    start_state = State(initial=True)
    init_for = State()
    wait = State()
    neigh = State()
    check = State()
    until = State()
    finish = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    @required_command
    def reset_completed(self) -> None: ...

    @guard
    def has_mark(self, ctx: TraversalContext) -> bool:
        return ctx.i < len(ctx.x)

    @guard
    def has_neighbor(self, ctx: TraversalContext) -> bool:
        return ctx.k < ctx.first[ctx.u + 1]

    @guard
    def is_undiscovered(self, ctx: TraversalContext) -> bool:
        return not ctx.x[ctx.w]

    @guard
    def frontier_nonempty(self, ctx: TraversalContext) -> bool:
        return ctx.l < ctx.r

    @action
    def initialize(self, ctx: TraversalContext, request: StartInput) -> None:
        ctx.request = request
        neighbors: list[set[int]] = [set() for _ in range(request.vertex_count + 1)]
        for u, v in request.edges:
            neighbors[u].add(v)
            neighbors[v].add(u)

        # Индекс 0 не используется. first[u+1] — конец списка соседей u.
        adj = [0]
        first = [0, 1]
        for vertex in range(1, request.vertex_count + 1):
            adj.extend(sorted(neighbors[vertex]))
            first.append(len(adj))
        ctx.adj = tuple(adj)
        ctx.first = tuple(first)
        ctx.x = [False] * (request.vertex_count + 1)
        ctx.frontier = [0] * (request.vertex_count + 1)

    @action
    def clear_mark(self, ctx: TraversalContext) -> None:
        ctx.x[ctx.i] = False
        ctx.i += 1

    @action
    def add_source(self, ctx: TraversalContext) -> None:
        assert ctx.request is not None
        source = ctx.request.source
        ctx.frontier[ctx.r] = source
        ctx.r += 1
        ctx.x[source] = True

    @action
    def extract(self, ctx: TraversalContext) -> None:
        assert ctx.request is not None
        if ctx.request.mode is TraversalMode.BFS:
            ctx.u = ctx.frontier[ctx.l]
            ctx.l += 1
        else:
            ctx.r -= 1
            ctx.u = ctx.frontier[ctx.r]
        ctx.order.append(ctx.u)

    @action
    def begin_neighbors(self, ctx: TraversalContext) -> None:
        ctx.k = ctx.first[ctx.u]

    @action
    def read_neighbor(self, ctx: TraversalContext) -> None:
        ctx.w = ctx.adj[ctx.k]
        ctx.k += 1

    @action
    def discover(self, ctx: TraversalContext) -> None:
        ctx.frontier[ctx.r] = ctx.w
        ctx.r += 1
        ctx.x[ctx.w] = True
        ctx.tree_edges.append((ctx.u, ctx.w))

    @action(emit=next_tick)
    def schedule_tick(self, ctx: TraversalContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: TraversalContext, emit: Emit) -> None:
        emit(ctx.snapshot(finished=False))

    @action(emit=draw)
    def publish_final(self, ctx: TraversalContext, emit: Emit) -> None:
        emit(ctx.snapshot(finished=True))

    @action(emit=reset_completed)
    def clear(self, ctx: TraversalContext, emit: Emit) -> None:
        ctx.request = None
        ctx.adj = ctx.first = ()
        ctx.x.clear()
        ctx.frontier.clear()
        ctx.order.clear()
        ctx.tree_edges.clear()
        ctx.i = ctx.l = ctx.r = 1
        ctx.u = ctx.k = ctx.w = 0
        emit()

    on_start = transition(
        source=start_state, event=start, actions=(initialize, schedule_tick), target=init_for,
    )
    init_mark = transition(
        source=init_for, event=tick, guard=has_mark, actions=(clear_mark, schedule_tick), target=init_for,
    )
    init_done = transition(
        source=init_for, event=tick, otherwise=True, actions=(add_source, extract, publish), target=wait,
    )
    after_draw = transition(
        source=wait, event=ret_comp, actions=(begin_neighbors, schedule_tick), target=neigh,
    )
    neighbor_step = transition(
        source=neigh, event=tick, guard=has_neighbor, actions=(read_neighbor, schedule_tick), target=check,
    )
    neighbors_done = transition(
        source=neigh, event=tick, otherwise=True, actions=(schedule_tick,), target=until,
    )
    new_neighbor = transition(
        source=check, event=tick, guard=is_undiscovered, actions=(discover, schedule_tick), target=neigh,
    )
    seen_neighbor = transition(
        source=check, event=tick, otherwise=True, actions=(schedule_tick,), target=neigh,
    )
    next_vertex = transition(
        source=until, event=tick, guard=frontier_nonempty, actions=(extract, publish), target=wait,
    )
    complete = transition(
        source=until, event=tick, otherwise=True, actions=(publish_final,), target=finish,
    )
    reset_idle = transition(source=start_state, event=reset, actions=(clear,), target=start_state)
    reset_waiting = transition(source=wait, event=reset, actions=(clear,), target=start_state)
    reset_finished = transition(source=finish, event=reset, actions=(clear,), target=start_state)
