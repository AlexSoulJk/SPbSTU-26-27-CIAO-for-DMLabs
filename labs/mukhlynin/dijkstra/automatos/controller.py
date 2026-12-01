"""Буквальный перевод Controller из отчёта: один tick на каждый ромб."""

from dataclasses import dataclass, field
from math import inf

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import GraphSnapshot, StartInput


@dataclass
class DijkstraContext(AutomatonContext):
    weights: tuple[tuple[float, ...], ...] = ()
    source: int = 0
    distances: list[float] = field(default_factory=list)
    predecessors: list[int] = field(default_factory=list)
    in_queue: list[bool] = field(default_factory=list)
    qsize: int = 0
    current: int = 0
    i: int = 1
    j: int = 1
    v: int = 1
    best: int = 0


class DijkstraController(ControllerAutomaton[DijkstraContext]):
    start_state = State(initial=True)
    init_for = State()
    wait = State()
    main = State()
    extract_scan = State()
    extract_candidate = State()
    check_min = State()
    neighbors = State()
    relax = State()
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
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    @guard
    def has_init_item(self, ctx: DijkstraContext) -> bool:
        return ctx.i <= len(ctx.weights)

    @guard
    def queue_nonempty(self, ctx: DijkstraContext) -> bool:
        return ctx.qsize > 0

    @guard
    def has_scan_item(self, ctx: DijkstraContext) -> bool:
        return ctx.j <= len(ctx.weights)

    @guard
    def better_candidate(self, ctx: DijkstraContext) -> bool:
        j = ctx.j - 1
        return ctx.in_queue[j] and (
            ctx.best == 0 or ctx.distances[j] < ctx.distances[ctx.best - 1]
        )

    @guard
    def unreachable(self, ctx: DijkstraContext) -> bool:
        return ctx.distances[ctx.current - 1] == inf

    @guard
    def has_neighbor(self, ctx: DijkstraContext) -> bool:
        return ctx.v <= len(ctx.weights)

    @guard
    def can_relax(self, ctx: DijkstraContext) -> bool:
        v = ctx.v - 1
        return (
            ctx.in_queue[v]
            and ctx.weights[ctx.current - 1][v] < inf
            and ctx.distances[ctx.current - 1] + ctx.weights[ctx.current - 1][v]
            < ctx.distances[v]
        )

    @action
    def initialize(self, ctx: DijkstraContext, request: StartInput) -> None:
        ctx.weights = request.weights
        ctx.source = request.source
        ctx.distances = [inf] * len(request.weights)
        ctx.predecessors = [0] * len(request.weights)
        ctx.in_queue = [False] * len(request.weights)
        ctx.i = 1

    @action
    def init_item(self, ctx: DijkstraContext) -> None:
        index = ctx.i - 1
        ctx.distances[index] = inf
        ctx.predecessors[index] = 0
        ctx.in_queue[index] = True
        ctx.i += 1

    @action
    def finish_init(self, ctx: DijkstraContext) -> None:
        ctx.distances[ctx.source - 1] = 0
        ctx.qsize = len(ctx.weights)
        ctx.current = 0

    @action
    def begin_scan(self, ctx: DijkstraContext) -> None:
        ctx.j = 1
        ctx.best = 0

    @action
    def choose_candidate(self, ctx: DijkstraContext) -> None:
        ctx.best = ctx.j
        ctx.j += 1

    @action
    def skip_candidate(self, ctx: DijkstraContext) -> None:
        ctx.j += 1

    @action
    def set_current(self, ctx: DijkstraContext) -> None:
        ctx.current = ctx.best

    @action
    def extract_current(self, ctx: DijkstraContext) -> None:
        ctx.in_queue[ctx.current - 1] = False
        ctx.qsize -= 1
        ctx.v = 1

    @action
    def relax_neighbor(self, ctx: DijkstraContext) -> None:
        v = ctx.v - 1
        ctx.distances[v] = ctx.distances[ctx.current - 1] + ctx.weights[ctx.current - 1][v]
        ctx.predecessors[v] = ctx.current
        ctx.v += 1

    @action
    def skip_neighbor(self, ctx: DijkstraContext) -> None:
        ctx.v += 1

    @action(emit=next_tick)
    def schedule_tick(self, ctx: DijkstraContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: DijkstraContext, emit: Emit) -> None:
        emit(GraphSnapshot(
            ctx.weights, ctx.source, ctx.current, tuple(ctx.distances),
            tuple(ctx.predecessors), tuple(ctx.in_queue),
        ))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=init_for)
    init_item_step = transition(source=init_for, event=tick, guard=has_init_item, actions=(init_item, schedule_tick), target=init_for)
    init_complete = transition(source=init_for, event=tick, otherwise=True, actions=(finish_init, publish), target=wait)
    after_draw = transition(source=wait, event=ret_comp, actions=(schedule_tick,), target=main)
    while_continue = transition(source=main, event=tick, guard=queue_nonempty, actions=(begin_scan, schedule_tick), target=extract_scan)
    while_finish = transition(source=main, event=tick, otherwise=True, target=finish)
    scan_continue = transition(source=extract_scan, event=tick, guard=has_scan_item, actions=(schedule_tick,), target=extract_candidate)
    scan_finish = transition(source=extract_scan, event=tick, otherwise=True, actions=(set_current, schedule_tick), target=check_min)
    candidate_better = transition(source=extract_candidate, event=tick, guard=better_candidate, actions=(choose_candidate, schedule_tick), target=extract_scan)
    candidate_other = transition(source=extract_candidate, event=tick, otherwise=True, actions=(skip_candidate, schedule_tick), target=extract_scan)
    stop_unreachable = transition(source=check_min, event=tick, guard=unreachable, target=finish)
    extract = transition(source=check_min, event=tick, otherwise=True, actions=(extract_current, schedule_tick), target=neighbors)
    neighbor_continue = transition(source=neighbors, event=tick, guard=has_neighbor, actions=(schedule_tick,), target=relax)
    neighbor_finish = transition(source=neighbors, event=tick, otherwise=True, actions=(publish,), target=wait)
    relax_edge = transition(source=relax, event=tick, guard=can_relax, actions=(relax_neighbor, schedule_tick), target=neighbors)
    skip_edge = transition(source=relax, event=tick, otherwise=True, actions=(skip_neighbor, schedule_tick), target=neighbors)
