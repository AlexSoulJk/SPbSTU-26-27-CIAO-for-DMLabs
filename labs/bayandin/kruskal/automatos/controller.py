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

from ..contracts import Edge, GraphData, Phase, Res, Snap


@dataclass
class KruskalCtx(AutomatonContext):
    p: int = 0
    edges: list[Edge] = field(default_factory=list)
    mst: list[Edge] = field(default_factory=list)
    skipped: list[Edge] = field(default_factory=list)
    parent: dict[int, int] = field(default_factory=dict)
    k: int = 0
    last_e: Edge | None = None
    last_res: Res = Res.NONE
    total_w: int = 0
    step: int = 0
    next_phase: Phase = Phase.IDLE

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


class KruskalController(ControllerAutomaton[KruskalCtx]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, data: GraphData) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, snap: Snap) -> None: ...

    @guard(text="p <= 1 или E пуст")
    def is_empty(self, ctx: KruskalCtx, data: GraphData) -> bool:
        return data.p <= 1 or not data.edges

    @guard(text="z(T + E[k]) > 0")
    def has_cycle(self, ctx: KruskalCtx) -> bool:
        e = ctx.edges[ctx.k]
        return ctx.find(e.u) == ctx.find(e.v)

    @guard(text="идёт работа")
    def is_run(self, ctx: KruskalCtx) -> bool:
        return ctx.next_phase is Phase.RUN

    @guard(text="остов готов")
    def is_done(self, ctx: KruskalCtx) -> bool:
        return ctx.next_phase is Phase.DONE

    @action(text="инициализация E, T, k")
    def init_data(self, ctx: KruskalCtx, data: GraphData) -> None:
        ctx.p = data.p
        ctx.edges = sorted(data.edges, key=lambda e: (e.w, e.u, e.v))
        ctx.mst = []
        ctx.skipped = []
        ctx.parent = {v: v for v in range(1, data.p + 1)}
        ctx.k = 0
        ctx.last_e = None
        ctx.last_res = Res.NONE
        ctx.total_w = 0
        ctx.step = 0
        ctx.next_phase = Phase.DONE if (data.p <= 1 or not ctx.edges) else Phase.RUN

    @action(text="пропуск ребра (цикл)")
    def skip_e(self, ctx: KruskalCtx) -> None:
        e = ctx.edges[ctx.k]
        ctx.skipped.append(e)
        ctx.last_e = e
        ctx.last_res = Res.SKIP
        ctx.k += 1
        ctx.step += 1
        ctx.next_phase = Phase.DONE if ctx.k >= len(ctx.edges) else Phase.RUN

    @action(text="T := T + E[k]")
    def add_e(self, ctx: KruskalCtx) -> None:
        e = ctx.edges[ctx.k]
        ctx.union(e.u, e.v)
        ctx.mst.append(e)
        ctx.total_w += e.w
        ctx.last_e = e
        ctx.last_res = Res.ADD
        ctx.k += 1
        ctx.step += 1
        if len(ctx.mst) >= ctx.p - 1 or ctx.k >= len(ctx.edges):
            ctx.next_phase = Phase.DONE
        else:
            ctx.next_phase = Phase.RUN

    @action(text="сброс")
    def clear_all(self, ctx: KruskalCtx) -> None:
        ctx.mst = []
        ctx.skipped = []
        ctx.parent = {v: v for v in range(1, ctx.p + 1)}
        ctx.k = 0
        ctx.last_e = None
        ctx.last_res = Res.NONE
        ctx.total_w = 0
        ctx.step = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: KruskalCtx, emit: Emit) -> None:
        emit(
            Snap(
                p=ctx.p,
                edges=tuple(ctx.edges),
                mst=tuple(ctx.mst),
                skipped=tuple(ctx.skipped),
                k=ctx.k,
                last_e=ctx.last_e,
                last_res=ctx.last_res,
                total_w=ctx.total_w,
                step=ctx.step,
                phase=ctx.next_phase,
            )
        )

    on_empty_start = transition(
        source=idle,
        event=start,
        guard=is_empty,
        actions=(init_data, send_snap),
        target=wait,
    )
    on_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(init_data, send_snap),
        target=wait,
    )
    on_cycle = transition(
        source=ready,
        event=tick,
        guard=has_cycle,
        actions=(skip_e, send_snap),
        target=wait,
    )
    on_add = transition(
        source=ready,
        event=tick,
        otherwise=True,
        actions=(add_e, send_snap),
        target=wait,
    )
    on_ret_run = transition(source=wait, event=ret_comp, guard=is_run, target=ready)
    on_ret_done = transition(source=wait, event=ret_comp, guard=is_done, target=completed)
    on_ret_idle = transition(source=wait, event=ret_comp, otherwise=True, target=idle)
    on_reset_1 = transition(source=ready, event=reset, actions=(clear_all, send_snap), target=wait)
    on_reset_2 = transition(source=completed, event=reset, actions=(clear_all, send_snap), target=wait)
    on_fin_1 = transition(source=idle, event=finish, target=done)
    on_fin_2 = transition(source=ready, event=finish, target=done)
    on_fin_3 = transition(source=completed, event=finish, target=done)


__all__ = ["KruskalController", "KruskalCtx"]