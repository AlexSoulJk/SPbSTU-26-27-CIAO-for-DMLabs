from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, State, action, guard,
                  provided_command, required_command, transition, Emit)
from ..contracts import StartInput


def build_graph(p: int, edges: tuple[tuple[int, int], ...]):
    q = len(edges)
    adj = [0] * (2 * q + 1)
    rev = [0] * (2 * q + 1)
    lo = [0] * (p + 1)
    hi = [0] * (p + 1)
    deg = [0] * (p + 1)
    for x, y in edges:
        deg[x] += 1
        deg[y] += 1
    pos = 1
    for x in range(1, p + 1):
        lo[x] = pos
        hi[x] = pos + deg[x]
        pos += deg[x]
    cur = lo[:]
    for x, y in edges:
        adj[cur[x]] = y
        rev[cur[x]] = cur[y]
        adj[cur[y]] = x
        rev[cur[y]] = cur[x]
        cur[x] += 1
        cur[y] += 1
    return adj, rev, lo, hi


@dataclass
class ControllerContext(AutomatonContext):
    p: int = 0
    q: int = 0
    v0: int = 0
    adj: list[int] = field(default_factory=list)
    rev: list[int] = field(default_factory=list)
    lo: list[int] = field(default_factory=list)
    hi: list[int] = field(default_factory=list)
    ST: list[int] = field(default_factory=list)
    Z: list[int] = field(default_factory=list)
    s: int = 0
    z: int = 0
    v: int = 0
    u: int = 0
    r: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    start_state = State(initial=True)
    loop = State()
    test = State()
    wait = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...
    @provided_command
    def tick(self) -> None: ...
    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def tick_self(self) -> None: ...
    @required_command
    def draw(self, v: int, z: int, Z: tuple[int, ...]) -> None: ...

    @guard(text="s > 0")
    def has_stack(self, ctx: ControllerContext) -> bool:
        return ctx.s > 0

    @guard(text="lo[v] = hi[v]")
    def list_empty(self, ctx: ControllerContext) -> bool:
        return ctx.lo[ctx.v] == ctx.hi[ctx.v]

    @action(emit=tick_self, text="s:=1, ST[1]:=v0")
    def init(self, ctx: ControllerContext, request: StartInput, emit: Emit) -> None:
        ctx.p, ctx.v0 = request.p, request.v0
        ctx.q = len(request.edges)
        ctx.adj, ctx.rev, ctx.lo, ctx.hi = build_graph(ctx.p, request.edges)
        ctx.ST = [0] * (ctx.q + 2)
        ctx.Z = [0] * (ctx.q + 2)
        ctx.s = 1
        ctx.ST[1] = ctx.v0
        ctx.z = 0
        emit()

    @action(emit=tick_self, text="v:=ST[s]")
    def peek(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.v = ctx.ST[ctx.s]
        emit()

    @action(emit=draw, text="z:=z+1, Z[z]:=v, s:=s-1")
    def yield_vertex(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.z += 1
        ctx.Z[ctx.z] = ctx.v
        ctx.s -= 1
        emit(ctx.v, ctx.z, tuple(ctx.Z[1:ctx.z + 1]))

    @action(emit=tick_self, text="выбор и удаление ребра, u в стек")
    def advance(self, ctx: ControllerContext, emit: Emit) -> None:
        v = ctx.v
        j = ctx.lo[v]
        ctx.u = ctx.adj[j]
        ctx.r = ctx.rev[j]
        ctx.lo[v] = j + 1
        u = ctx.u
        r = ctx.r
        m = ctx.lo[u]
        ctx.adj[r] = ctx.adj[m]
        ctx.rev[r] = ctx.rev[m]
        ctx.rev[ctx.rev[r]] = r
        ctx.lo[u] = m + 1
        ctx.s += 1
        ctx.ST[ctx.s] = u
        emit()

    @action(emit=tick_self, text="возврат из View")
    def resume(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    on_start = transition(source=start_state, event=start, actions=(init,), target=loop)
    on_loop_yes = transition(source=loop, event=tick, guard=has_stack, actions=(peek,), target=test)
    on_loop_no = transition(source=loop, event=tick, otherwise=True, target=finish)
    on_test_yield = transition(source=test, event=tick, guard=list_empty,
                               actions=(yield_vertex,), target=wait)
    on_test_advance = transition(source=test, event=tick, otherwise=True,
                                 actions=(advance,), target=loop)
    on_wait_ack = transition(source=wait, event=ret_comp, actions=(resume,), target=loop)

    @provided_command
    def reset(self) -> None: ...

    @action(text="сброс модели для нового запуска")
    def clear(self, ctx: ControllerContext) -> None:
        ctx.p = ctx.q = ctx.v0 = 0
        ctx.adj = ctx.rev = ctx.lo = ctx.hi = []
        ctx.ST = ctx.Z = []
        ctx.s = ctx.z = ctx.v = ctx.u = ctx.r = 0

    on_reset = transition(source=finish, event=reset, actions=(clear,), target=start_state)
    on_reset_loop = transition(source=loop, event=reset, actions=(clear,), target=start_state)
    on_reset_test = transition(source=test, event=reset, actions=(clear,), target=start_state)
    on_reset_wait = transition(source=wait, event=reset, actions=(clear,), target=start_state)