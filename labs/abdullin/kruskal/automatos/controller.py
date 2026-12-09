"""Автомат Controller алгоритма Краскала."""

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

from ..contracts import Edge, KruskalSnapshot, StartInput


@dataclass
class KruskalContext(AutomatonContext):
    vertex_count: int = 0
    edges: tuple[Edge, ...] = ()
    parent: list[int] = field(default_factory=list)
    rank: list[int] = field(default_factory=list)
    mst_indices: list[int] = field(default_factory=list)
    rejected_indices: list[int] = field(default_factory=list)
    added_index: int | None = None
    total_weight: float = 0.0
    i: int = 1
    k: int = 0


def _find(parent: list[int], x: int) -> int:
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


class KruskalController(ControllerAutomaton[KruskalContext]):
    start_state = State(initial=True)
    for_i = State()
    while_k = State()
    wait = State()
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
    def draw(self, snapshot: KruskalSnapshot) -> None: ...

    @guard
    def need_more_edges(self, ctx: KruskalContext) -> bool:
        return ctx.i < ctx.vertex_count

    @guard
    def edge_creates_cycle(self, ctx: KruskalContext) -> bool:
        if ctx.k >= len(ctx.edges):
            return False
        edge = ctx.edges[ctx.k]
        return _find(ctx.parent, edge.u) == _find(ctx.parent, edge.v)

    @guard
    def edge_is_safe(self, ctx: KruskalContext) -> bool:
        if ctx.k >= len(ctx.edges):
            return False
        edge = ctx.edges[ctx.k]
        return _find(ctx.parent, edge.u) != _find(ctx.parent, edge.v)

    @action
    def initialize(self, ctx: KruskalContext, request: StartInput) -> None:
        ctx.vertex_count = request.vertex_count
        ctx.edges = tuple(sorted(request.edges, key=lambda e: (e.weight, e.u, e.v)))
        ctx.parent = list(range(request.vertex_count + 1))
        ctx.rank = [0] * (request.vertex_count + 1)
        ctx.mst_indices = []
        ctx.rejected_indices = []
        ctx.added_index = None
        ctx.total_weight = 0.0
        ctx.i = 1
        ctx.k = 0

    @action
    def skip_cycle_edge(self, ctx: KruskalContext) -> None:
        ctx.rejected_indices.append(ctx.k)
        ctx.k += 1

    @action
    def add_safe_edge(self, ctx: KruskalContext) -> None:
        edge = ctx.edges[ctx.k]
        ru = _find(ctx.parent, edge.u)
        rv = _find(ctx.parent, edge.v)
        if ctx.rank[ru] < ctx.rank[rv]:
            ctx.parent[ru] = rv
        elif ctx.rank[ru] > ctx.rank[rv]:
            ctx.parent[rv] = ru
        else:
            ctx.parent[rv] = ru
            ctx.rank[ru] += 1
        ctx.mst_indices.append(ctx.k)
        ctx.added_index = ctx.k
        ctx.total_weight += edge.weight
        ctx.k += 1

    @action
    def advance_i(self, ctx: KruskalContext) -> None:
        ctx.i += 1

    @action(emit=next_tick)
    def schedule_tick(self, ctx: KruskalContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: KruskalContext, emit: Emit) -> None:
        emit(
            KruskalSnapshot(
                vertex_count=ctx.vertex_count,
                edges=ctx.edges,
                mst_indices=tuple(ctx.mst_indices),
                rejected_indices=tuple(ctx.rejected_indices),
                added_index=ctx.added_index,
                total_weight=ctx.total_weight,
                finished=False,
            )
        )

    @action(emit=draw)
    def publish_final(self, ctx: KruskalContext, emit: Emit) -> None:
        emit(
            KruskalSnapshot(
                vertex_count=ctx.vertex_count,
                edges=ctx.edges,
                mst_indices=tuple(ctx.mst_indices),
                rejected_indices=tuple(ctx.rejected_indices),
                added_index=None,
                total_weight=ctx.total_weight,
                finished=True,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize, schedule_tick),
        target=for_i,
    )
    for_continue = transition(
        source=for_i,
        event=tick,
        guard=need_more_edges,
        actions=(schedule_tick,),
        target=while_k,
    )
    for_done = transition(
        source=for_i,
        event=tick,
        otherwise=True,
        actions=(publish_final,),
        target=finish,
    )
    while_cycle = transition(
        source=while_k,
        event=tick,
        guard=edge_creates_cycle,
        actions=(skip_cycle_edge, schedule_tick),
        target=while_k,
    )
    while_safe = transition(
        source=while_k,
        event=tick,
        guard=edge_is_safe,
        actions=(add_safe_edge, publish_step),
        target=wait,
    )
    while_exhausted = transition(
        source=while_k,
        event=tick,
        otherwise=True,
        actions=(publish_final,),
        target=finish,
    )
    after_draw = transition(
        source=wait,
        event=ret_comp,
        actions=(advance_i, schedule_tick),
        target=for_i,
    )
