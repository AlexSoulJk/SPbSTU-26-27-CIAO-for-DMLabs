from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Removal, Search


@dataclass
class Context(AutomatonContext):
    request: Removal | None = None
    live: list[bool] = field(default_factory=list)
    degrees: list[int] = field(default_factory=list)
    v: int = 0
    x: int = 0


class Remover(ControllerAutomaton[Context]):
    idle = State(initial=True)
    del_head = State()
    del_if = State()
    upd_head = State()
    upd_if = State()

    @provided_command
    def remove(self, request: Removal) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def again(self) -> None: ...

    @required_command
    def removed(self, result: Search) -> None: ...

    @action
    def begin(self, ctx: Context, request: Removal) -> None:
        ctx.request = request
        ctx.live = list(request.search.live)
        ctx.degrees = list(request.search.degrees)
        ctx.v = 0

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def drop(self, ctx: Context) -> None:
        ctx.live[ctx.v] = False
        ctx.x = 0

    @action
    def next_vertex(self, ctx: Context) -> None:
        ctx.v += 1

    @action
    def next_neighbor(self, ctx: Context) -> None:
        ctx.x += 1

    @action
    def decrement(self, ctx: Context) -> None:
        ctx.degrees[ctx.x] -= 1

    @action(emit=removed)
    def reply(self, ctx: Context, emit: Emit) -> None:
        emit(Search(tuple(ctx.live), tuple(ctx.degrees)))

    @guard
    def has_vertex(self, ctx: Context) -> bool:
        return ctx.v < len(ctx.live)

    @guard
    def in_neighborhood(self, ctx: Context) -> bool:
        return ctx.live[ctx.v] and (ctx.v == ctx.request.vertex or bool(ctx.request.graph.adj[ctx.request.vertex][ctx.v]))

    @guard
    def has_neighbor(self, ctx: Context) -> bool:
        return ctx.x < len(ctx.live)

    @guard
    def linked(self, ctx: Context) -> bool:
        return ctx.live[ctx.x] and bool(ctx.request.graph.adj[ctx.v][ctx.x])

    begin_remove = transition(
        source=idle, event=remove,
        actions=(begin, schedule,), target=del_head,
    )

    inspect = transition(
        source=del_head, event=tick, guard=has_vertex,
        actions=(schedule,), target=del_if,
    )

    return_result = transition(
        source=del_head, event=tick, otherwise=True,
        actions=(reply,), target=idle,
    )

    delete = transition(
        source=del_if, event=tick, guard=in_neighborhood,
        actions=(drop, schedule,), target=upd_head,
    )

    skip = transition(
        source=del_if, event=tick, otherwise=True,
        actions=(next_vertex, schedule,), target=del_head,
    )

    inspect_neighbor = transition(
        source=upd_head, event=tick, guard=has_neighbor,
        actions=(schedule,), target=upd_if,
    )

    finish_neighbors = transition(
        source=upd_head, event=tick, otherwise=True,
        actions=(next_vertex, schedule,), target=del_head,
    )

    update_degree = transition(
        source=upd_if, event=tick, guard=linked,
        actions=(decrement, next_neighbor, schedule,), target=upd_head,
    )

    skip_neighbor = transition(
        source=upd_if, event=tick, otherwise=True,
        actions=(next_neighbor, schedule,), target=upd_head,
    )
