"""Циклы Флойда — Уоршелла и передача кадров в View."""

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import CellCheck, Frame, GraphInput, Phase, Weight


@dataclass
class FloydContext(AutomatonContext):
    distances: list[list[Weight]] = field(default_factory=list)
    predecessors: list[list[Weight]] = field(default_factory=list)
    via: int = 0
    source: int = 0
    target: int = 0
    checks_done: int = 0
    phase: Phase = Phase.INITIAL
    check: CellCheck | None = None
    cycle_vertex: int | None = None

    @property
    def size(self) -> int:
        return len(self.distances)


class FloydController(ControllerAutomaton[FloydContext]):
    ready = State(initial=True)
    pivot_loop = State()
    row_loop = State()
    column_loop = State()
    displaying = State()
    paused = State()
    complete = State()

    @provided_command
    def start(self, graph: GraphInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def step(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @action
    def initialize(self, ctx: FloydContext, graph: GraphInput) -> None:
        ctx.distances = [list(row) for row in graph.weights]
        ctx.via = ctx.source = ctx.target = ctx.checks_done = 0
        ctx.phase = Phase.INITIAL
        ctx.check = None
        ctx.cycle_vertex = None
        for vertex, row in enumerate(ctx.distances):
            diagonal = row[vertex]
            row[vertex] = min(0, diagonal) if diagonal is not None else 0
        ctx.predecessors = [
            [source if value is not None else None for value in row]
            for source, row in enumerate(ctx.distances)
        ]
        self.mark_negative_cycle(ctx)

    @staticmethod
    def mark_negative_cycle(ctx: FloydContext) -> None:
        for vertex, row in enumerate(ctx.distances):
            value = row[vertex]
            if value is not None and value < 0:
                ctx.phase = Phase.NEGATIVE_CYCLE
                ctx.cycle_vertex = vertex
                return

    @guard
    def has_pivot(self, ctx: FloydContext) -> bool:
        return ctx.via < ctx.size

    @guard
    def has_row(self, ctx: FloydContext) -> bool:
        return ctx.source < ctx.size

    @guard
    def has_column(self, ctx: FloydContext) -> bool:
        return ctx.target < ctx.size

    @guard
    def at_first_step(self, ctx: FloydContext) -> bool:
        return ctx.checks_done == 0

    @guard
    def is_terminal(self, ctx: FloydContext) -> bool:
        return ctx.phase.terminal

    @action
    def set_first_row(self, ctx: FloydContext) -> None:
        ctx.source = 0

    @action
    def set_first_column(self, ctx: FloydContext) -> None:
        ctx.target = 0

    @action
    def move_row(self, ctx: FloydContext) -> None:
        ctx.source += 1

    @action
    def move_pivot(self, ctx: FloydContext) -> None:
        ctx.via += 1

    @action
    def compare_path(self, ctx: FloydContext) -> None:
        via, source, target = ctx.via, ctx.source, ctx.target
        distances = ctx.distances
        previous = distances[source][target]
        left, right = distances[source][via], distances[via][target]
        if left is not None and right is not None:
            candidate = left + right
            if previous is None or candidate < previous:
                distances[source][target] = candidate
                ctx.predecessors[source][target] = ctx.predecessors[via][target]
        result = distances[source][target]
        ctx.check = CellCheck(via, source, target, previous, left, right, result)
        ctx.phase = Phase.RELAXATION
        ctx.checks_done += 1
        ctx.target += 1
        # A negative diagonal is a witness even before the pivot's last pair.
        if source == target and result is not None and result < 0:
            ctx.phase = Phase.NEGATIVE_CYCLE
            ctx.cycle_vertex = source

    @action
    def mark_finished(self, ctx: FloydContext) -> None:
        ctx.phase = Phase.FINISHED
        ctx.check = None

    @action(emit=next_tick)
    def schedule(self, ctx: FloydContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: FloydContext, emit: Emit) -> None:
        emit(Frame(
            tuple(tuple(row) for row in ctx.distances),
            tuple(tuple(row) for row in ctx.predecessors),
            ctx.phase, ctx.checks_done, ctx.check, ctx.cycle_vertex,
        ))

    begin = transition(source=ready, event=start, actions=(initialize, publish), target=displaying)
    done_painting = transition(source=displaying, event=ret_comp, guard=is_terminal, target=complete)
    wait_for_step = transition(source=displaying, event=ret_comp, otherwise=True, target=paused)
    first_step = transition(source=paused, event=step, guard=at_first_step,
                            actions=(schedule,), target=pivot_loop)
    resume = transition(source=paused, event=step, otherwise=True, actions=(schedule,), target=column_loop)
    rewind = transition(source=paused, event=reset, target=ready)
    reset_complete = transition(source=complete, event=reset, target=ready)

    open_pivot = transition(source=pivot_loop, event=tick, guard=has_pivot,
                            actions=(set_first_row, schedule), target=row_loop)
    finish = transition(source=pivot_loop, event=tick, otherwise=True,
                        actions=(mark_finished, publish), target=displaying)
    open_row = transition(source=row_loop, event=tick, guard=has_row,
                          actions=(set_first_column, schedule), target=column_loop)
    next_pivot = transition(source=row_loop, event=tick, otherwise=True,
                            actions=(move_pivot, schedule), target=pivot_loop)
    evaluate = transition(source=column_loop, event=tick, guard=has_column,
                          actions=(compare_path, publish), target=displaying)
    next_row = transition(source=column_loop, event=tick, otherwise=True,
                          actions=(move_row, schedule), target=row_loop)
