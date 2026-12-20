from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Input, Frame, Search, Removal


@dataclass
class Context(AutomatonContext):
    graph: Input | None = None
    live: list[bool] = field(default_factory=list)
    degrees: list[int] = field(default_factory=list)
    chosen: list[int] = field(default_factory=list)
    v: int = 0
    j: int = 0
    u: int = -1


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    init_v = State()
    init_j = State()
    wait = State()
    loop = State()
    wait_sel = State()
    wait_draw = State()
    wait_rem = State()
    wait_end = State()
    done = State(final=True)

    @provided_command
    def start(self, request: Input) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def again(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def select(self, request: Search) -> None: ...

    @provided_command
    def selected(self, vertex: int) -> None: ...

    @required_command
    def remove(self, request: Removal) -> None: ...

    @provided_command
    def removed(self, result: Search) -> None: ...

    @action
    def begin(self, ctx: Context, request: Input) -> None:
        ctx.graph = request
        ctx.live = [True] * len(request.adj)
        ctx.degrees = [0] * len(request.adj)
        ctx.v = 0
        ctx.chosen = []

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def start_row(self, ctx: Context) -> None:
        ctx.j = 0

    @action
    def sum_cell(self, ctx: Context) -> None:
        ctx.degrees[ctx.v] += ctx.graph.adj[ctx.v][ctx.j]
        ctx.j += 1

    @action
    def next_row(self, ctx: Context) -> None:
        ctx.v += 1

    @action(emit=draw)
    def initial_frame(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.graph, tuple(ctx.live), tuple(ctx.degrees), tuple(ctx.chosen), -1, 0))

    @action(emit=draw)
    def chosen_frame(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.graph, tuple(ctx.live), tuple(ctx.degrees), tuple(ctx.chosen), ctx.u, 1))

    @action(emit=draw)
    def removed_frame(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.graph, tuple(ctx.live), tuple(ctx.degrees), tuple(ctx.chosen), ctx.u, 2))

    @action(emit=draw)
    def final_frame(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.graph, tuple(ctx.live), tuple(ctx.degrees), tuple(ctx.chosen), -1, 3))

    @action(emit=select)
    def find_vertex(self, ctx: Context, emit: Emit) -> None:
        emit(Search(tuple(ctx.live), tuple(ctx.degrees)))

    @action
    def choose(self, ctx: Context, vertex: int) -> None:
        ctx.u = vertex
        ctx.chosen.append(vertex)

    @action(emit=remove)
    def drop_neighbors(self, ctx: Context, emit: Emit) -> None:
        emit(Removal(ctx.graph, Search(tuple(ctx.live), tuple(ctx.degrees)), ctx.u))

    @action
    def accept(self, ctx: Context, result: Search) -> None:
        ctx.live = list(result.live)
        ctx.degrees = list(result.degrees)

    @guard
    def has_row(self, ctx: Context) -> bool:
        return ctx.v < len(ctx.live)

    @guard
    def has_column(self, ctx: Context) -> bool:
        return ctx.j < len(ctx.live)

    @guard
    def nonempty(self, ctx: Context) -> bool:
        return any(ctx.live)

    initialize = transition(
        source=idle, event=start,
        actions=(begin, schedule,), target=init_v,
    )

    open_row = transition(
        source=init_v, event=tick, guard=has_row,
        actions=(start_row, schedule,), target=init_j,
    )

    initialized = transition(
        source=init_v, event=tick, otherwise=True,
        actions=(initial_frame,), target=wait,
    )

    count_edge = transition(
        source=init_j, event=tick, guard=has_column,
        actions=(sum_cell, schedule,), target=init_j,
    )

    close_row = transition(
        source=init_j, event=tick, otherwise=True,
        actions=(next_row, schedule,), target=init_v,
    )

    continue_loop = transition(
        source=wait, event=ret_comp,
        actions=(schedule,), target=loop,
    )

    call_selector = transition(
        source=loop, event=tick, guard=nonempty,
        actions=(find_vertex,), target=wait_sel,
    )

    complete = transition(
        source=loop, event=tick, otherwise=True,
        actions=(final_frame,), target=wait_end,
    )

    receive_vertex = transition(
        source=wait_sel, event=selected,
        actions=(choose, chosen_frame,), target=wait_draw,
    )

    call_remover = transition(
        source=wait_draw, event=ret_comp,
        actions=(drop_neighbors,), target=wait_rem,
    )

    receive_graph = transition(
        source=wait_rem, event=removed,
        actions=(accept, removed_frame,), target=wait,
    )

    finish = transition(
        source=wait_end, event=ret_comp,
        target=done,
    )
