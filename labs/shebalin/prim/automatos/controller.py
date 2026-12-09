"""Матричный алгоритм Прима в состояниях из отчёта."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import inf

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Edge, PrimSnapshot, StartInput, Weight


@dataclass
class ControllerContext(AutomatonContext):
    request: StartInput | None = None
    p: int = 0
    i: int = 0
    j: int = 1
    w: int = 0
    x: Weight = inf
    vertices: set[int] = field(default_factory=set)
    edges: list[Edge] = field(default_factory=list)
    alpha: list[int] = field(default_factory=list)
    beta: list[Weight] = field(default_factory=list)

    def weight(self, u: int, v: int) -> Weight:
        assert self.request is not None
        return self.request.matrix[u - 1][v - 1]


class Controller(ControllerAutomaton[ControllerContext]):
    begin = State(initial=True)
    init = State()
    init_label = State()
    wait = State()
    ready = State()
    round = State()
    scan = State()
    compare = State()
    update = State()
    relax = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def advance(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(i, S, T, a, b)")
    def draw(self, snapshot: PrimSnapshot) -> None: ...

    @required_command
    def clear(self) -> None: ...

    @guard(text="j ≤ p")
    def vertex_in_range(self, ctx: ControllerContext) -> bool:
        return ctx.j <= ctx.p

    @guard(text="C[u,j] < ∞")
    def adjacent_to_start(self, ctx: ControllerContext) -> bool:
        assert ctx.request is not None
        return ctx.weight(ctx.request.start_vertex, ctx.j) < inf

    @guard(text="i < p−1")
    def incomplete(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.p - 1

    @guard(text="j ∉ S and b[j] < x")
    def better_candidate(self, ctx: ControllerContext) -> bool:
        return ctx.j not in ctx.vertices and ctx.beta[ctx.j] < ctx.x

    @guard(text="j ∉ S and C[j,w] < b[j]")
    def better_label(self, ctx: ControllerContext) -> bool:
        return ctx.j not in ctx.vertices and ctx.weight(ctx.j, ctx.w) < ctx.beta[ctx.j]

    @action(text="S := {u}, T := ∅, i := 0, j := 1")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.request = request
        ctx.p = len(request.matrix)
        ctx.i = 0
        ctx.j = 1
        ctx.vertices = {request.start_vertex}
        ctx.edges = []
        ctx.alpha = [0] * (ctx.p + 1)
        ctx.beta = [inf] * (ctx.p + 1)

    @action(text="a[j] := u, b[j] := C[u,j]")
    def first_label(self, ctx: ControllerContext) -> None:
        assert ctx.request is not None
        ctx.alpha[ctx.j] = ctx.request.start_vertex
        ctx.beta[ctx.j] = ctx.weight(ctx.request.start_vertex, ctx.j)

    @action(text="a[j] := 0, b[j] := ∞")
    def missing_label(self, ctx: ControllerContext) -> None:
        ctx.alpha[ctx.j] = 0
        ctx.beta[ctx.j] = inf

    @action(text="j := j+1")
    def next_vertex(self, ctx: ControllerContext) -> None:
        ctx.j += 1

    @action(text="j := 1, x := ∞, w := 0")
    def begin_scan(self, ctx: ControllerContext) -> None:
        ctx.j = 1
        ctx.x = inf
        ctx.w = 0

    @action(text="w := j, x := b[j]")
    def choose_vertex(self, ctx: ControllerContext) -> None:
        ctx.w = ctx.j
        ctx.x = ctx.beta[ctx.j]

    @action(text="T := T ∪ {{a[w],w}}, S := S ∪ {w}, j := 1")
    def attach_vertex(self, ctx: ControllerContext) -> None:
        ctx.edges.append((ctx.alpha[ctx.w], ctx.w))
        ctx.vertices.add(ctx.w)
        ctx.j = 1

    @action(text="a[j] := w, b[j] := C[j,w]")
    def replace_label(self, ctx: ControllerContext) -> None:
        ctx.alpha[ctx.j] = ctx.w
        ctx.beta[ctx.j] = ctx.weight(ctx.j, ctx.w)

    @action(text="i := i+1")
    def complete_step(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: ControllerContext, emit: Emit) -> None:
        assert ctx.request is not None
        emit(PrimSnapshot(ctx.request, ctx.i, frozenset(ctx.vertices), tuple(ctx.edges),
                          tuple(ctx.alpha[1:]), tuple(ctx.beta[1:])))

    @action(emit=clear)
    def clear_data(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.request = None
        ctx.p = ctx.i = ctx.w = 0
        ctx.j = 1
        ctx.x = inf
        ctx.vertices.clear()
        ctx.edges.clear()
        ctx.alpha.clear()
        ctx.beta.clear()
        emit()

    on_start = transition(source=begin, event=start, actions=(initialize, schedule_tick), target=init)
    on_init = transition(source=init, event=tick, guard=vertex_in_range, actions=(schedule_tick,), target=init_label)
    on_init_done = transition(source=init, event=tick, otherwise=True, actions=(publish,), target=wait)
    on_neighbor = transition(source=init_label, event=tick, guard=adjacent_to_start,
                             actions=(first_label, next_vertex, schedule_tick), target=init)
    on_no_neighbor = transition(source=init_label, event=tick, otherwise=True,
                                actions=(missing_label, next_vertex, schedule_tick), target=init)

    # Пауза между кадрами добавлена для интерактивного режима. После последнего
    # кадра она не нужна: проверка round завершает автомат так же, как в отчёте.
    on_frame = transition(source=wait, event=ret_comp, guard=incomplete, target=ready)
    on_last_frame = transition(source=wait, event=ret_comp, otherwise=True, actions=(schedule_tick,), target=round)
    on_advance = transition(source=ready, event=advance, actions=(schedule_tick,), target=round)
    on_round = transition(source=round, event=tick, guard=incomplete, actions=(begin_scan, schedule_tick), target=scan)
    on_finish = transition(source=round, event=tick, otherwise=True, target=finish)

    on_scan = transition(source=scan, event=tick, guard=vertex_in_range, actions=(schedule_tick,), target=compare)
    on_scan_done = transition(source=scan, event=tick, otherwise=True,
                              actions=(attach_vertex, schedule_tick), target=update)
    on_choose = transition(source=compare, event=tick, guard=better_candidate,
                           actions=(choose_vertex, next_vertex, schedule_tick), target=scan)
    on_skip = transition(source=compare, event=tick, otherwise=True, actions=(next_vertex, schedule_tick), target=scan)
    on_update = transition(source=update, event=tick, guard=vertex_in_range, actions=(schedule_tick,), target=relax)
    on_update_done = transition(source=update, event=tick, otherwise=True, actions=(complete_step, publish), target=wait)
    on_replace = transition(source=relax, event=tick, guard=better_label,
                            actions=(replace_label, next_vertex, schedule_tick), target=update)
    on_keep = transition(source=relax, event=tick, otherwise=True, actions=(next_vertex, schedule_tick), target=update)
    on_reset_ready = transition(source=ready, event=reset, actions=(clear_data,), target=begin)
    on_reset_finish = transition(source=finish, event=reset, actions=(clear_data,), target=begin)
