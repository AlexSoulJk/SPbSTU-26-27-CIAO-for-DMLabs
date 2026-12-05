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

from ..contracts import (
    INF,
    StartInput,
    GraphSnapshot,
    Completion,
)


@dataclass
class ControllerContext(AutomatonContext):
    p: int = 0
    s: int = 0

    W: tuple = ()

    T: list = field(default_factory=list)
    Pi: list = field(default_factory=list)
    inQ: list = field(default_factory=list)

    qsize: int = 0

    u: int = 0
    i: int = 0
    j: int = 0
    v: int = 0
    best: int = 0

    tick_count: int = 0
    frame_count: int = 0


class DijkstraController(ControllerAutomaton[ControllerContext]):
    start_state = State(initial=True)

    init_for = State()
    wait = State()
    main = State()

    extract_scan = State()
    extract_candidate = State()
    check_min = State()

    neighbors = State()
    relax = State()

    finish = State()

    @provided_command
    def start(self, data: StartInput) -> None:
        pass

    @provided_command
    def tick(self) -> None:
        pass

    @provided_command
    def ret_comp(self) -> None:
        pass

    @provided_command
    def reset(self) -> None:
        pass

    @required_command
    def next_tick(self) -> None:
        pass

    @required_command
    def draw(self, frame: GraphSnapshot) -> None:
        pass

    @required_command
    def done(self, result: Completion) -> None:
        pass

    # ---------- Conditions ----------

    @guard
    def init_condition(self, ctx: ControllerContext) -> bool:
        return ctx.i <= ctx.p

    @guard
    def main_condition(self, ctx: ControllerContext) -> bool:
        return ctx.qsize > 0

    @guard
    def scan_condition(self, ctx: ControllerContext) -> bool:
        return ctx.j <= ctx.p

    @guard
    def candidate_condition(self, ctx: ControllerContext) -> bool:
        return (
            ctx.inQ[ctx.j] == 1
            and (
                ctx.best == 0
                or ctx.T[ctx.j] < ctx.T[ctx.best]
            )
        )

    @guard
    def infinity_condition(self, ctx: ControllerContext) -> bool:
        return ctx.T[ctx.u] == INF

    @guard
    def neighbors_condition(self, ctx: ControllerContext) -> bool:
        return ctx.v <= ctx.p

    @guard
    def relax_condition(self, ctx: ControllerContext) -> bool:
        return (
            ctx.inQ[ctx.v] == 1
            and ctx.W[ctx.u][ctx.v] < INF
            and ctx.T[ctx.u] + ctx.W[ctx.u][ctx.v]
            < ctx.T[ctx.v]
        )

    # ---------- Actions ----------

    @action(emit=next_tick)
    def initialize(
        self,
        ctx: ControllerContext,
        data: StartInput,
        emit: Emit,
    ) -> None:
        ctx.p = len(data.W)
        ctx.s = data.s

        ctx.W = (
            (INF,) * (ctx.p + 1),
        ) + tuple(
            (INF,) + tuple(row)
            for row in data.W
        )

        ctx.T = [INF] * (ctx.p + 1)
        ctx.Pi = [0] * (ctx.p + 1)
        ctx.inQ = [0] * (ctx.p + 1)

        ctx.i = 1
        ctx.u = 0
        ctx.j = 0
        ctx.v = 0
        ctx.best = 0
        ctx.qsize = 0

        ctx.tick_count = 0
        ctx.frame_count = 0

        emit()

    @action(emit=next_tick)
    def initialize_vertex(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.T[ctx.i] = INF
        ctx.Pi[ctx.i] = 0
        ctx.inQ[ctx.i] = 1

        ctx.i += 1

        emit()

    def make_snapshot(self, ctx: ControllerContext):
        ctx.frame_count += 1

        return GraphSnapshot(
            p=ctx.p,
            s=ctx.s,
            W=tuple(
                tuple(row[1:])
                for row in ctx.W[1:]
            ),
            T=tuple(ctx.T[1:]),
            Pi=tuple(ctx.Pi[1:]),
            inQ=tuple(ctx.inQ[1:]),
            u=ctx.u,
            qsize=ctx.qsize,
            tick_count=ctx.tick_count,
            view_tick_count=ctx.frame_count,
        )

    @action(emit=draw)
    def finish_initialization(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.T[ctx.s] = 0
        ctx.qsize = ctx.p
        ctx.u = 0

        emit(self.make_snapshot(ctx))

    @action(emit=next_tick)
    def continue_main(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        emit()

    @action(emit=next_tick)
    def initialize_scan(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.j = 1
        ctx.best = 0

        emit()

    @action(emit=next_tick)
    def count_tick(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        emit()

    @action(emit=next_tick)
    def select_candidate(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.best = ctx.j
        ctx.j += 1

        emit()

    @action(emit=next_tick)
    def skip_candidate(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.j += 1

        emit()

    @action(emit=next_tick)
    def finish_scan(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.u = ctx.best

        emit()

    @action(emit=next_tick)
    def extract_vertex(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.inQ[ctx.u] = 0
        ctx.qsize -= 1
        ctx.v = 1

        emit()

    @action(emit=next_tick)
    def update_distance(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.T[ctx.v] = (
            ctx.T[ctx.u] + ctx.W[ctx.u][ctx.v]
        )

        ctx.Pi[ctx.v] = ctx.u

        ctx.v += 1

        emit()

    @action(emit=next_tick)
    def skip_neighbor(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        ctx.v += 1

        emit()

    @action(emit=draw)
    def draw_result(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        emit(self.make_snapshot(ctx))

    @action(emit=done)
    def finish_algorithm(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        emit(Completion(ctx.tick_count))

    @action
    def clear(self, ctx: ControllerContext) -> None:
        ctx.p = 0
        ctx.s = 0

        ctx.W = ()
        ctx.T = []
        ctx.Pi = []
        ctx.inQ = []

        ctx.qsize = 0
        ctx.u = 0
        ctx.i = 0
        ctx.j = 0
        ctx.v = 0
        ctx.best = 0

        ctx.tick_count = 0
        ctx.frame_count = 0

    # ---------- Transitions ----------

    t_start = transition(
        source=start_state,
        event=start,
        target=init_for,
        actions=(initialize,),
    )

    t_init_vertex = transition(
        source=init_for,
        event=tick,
        target=init_for,
        guard=init_condition,
        actions=(initialize_vertex,),
    )

    t_init_done = transition(
        source=init_for,
        event=tick,
        target=wait,
        otherwise=True,
        actions=(finish_initialization,),
    )

    t_continue = transition(
        source=wait,
        event=ret_comp,
        target=main,
        actions=(continue_main,),
    )

    t_main = transition(
        source=main,
        event=tick,
        target=extract_scan,
        guard=main_condition,
        actions=(initialize_scan,),
    )

    t_main_done = transition(
        source=main,
        event=tick,
        target=finish,
        otherwise=True,
        actions=(finish_algorithm,),
    )

    t_scan = transition(
        source=extract_scan,
        event=tick,
        target=extract_candidate,
        guard=scan_condition,
        actions=(count_tick,),
    )

    t_scan_done = transition(
        source=extract_scan,
        event=tick,
        target=check_min,
        otherwise=True,
        actions=(finish_scan,),
    )

    t_candidate = transition(
        source=extract_candidate,
        event=tick,
        target=extract_scan,
        guard=candidate_condition,
        actions=(select_candidate,),
    )

    t_skip_candidate = transition(
        source=extract_candidate,
        event=tick,
        target=extract_scan,
        otherwise=True,
        actions=(skip_candidate,),
    )

    t_unreachable = transition(
        source=check_min,
        event=tick,
        target=finish,
        guard=infinity_condition,
        actions=(finish_algorithm,),
    )

    t_extract = transition(
        source=check_min,
        event=tick,
        target=neighbors,
        otherwise=True,
        actions=(extract_vertex,),
    )

    t_neighbors = transition(
        source=neighbors,
        event=tick,
        target=relax,
        guard=neighbors_condition,
        actions=(count_tick,),
    )

    t_neighbors_done = transition(
        source=neighbors,
        event=tick,
        target=wait,
        otherwise=True,
        actions=(draw_result,),
    )

    t_relax = transition(
        source=relax,
        event=tick,
        target=neighbors,
        guard=relax_condition,
        actions=(update_distance,),
    )

    t_skip_neighbor = transition(
        source=relax,
        event=tick,
        target=neighbors,
        otherwise=True,
        actions=(skip_neighbor,),
    )

    t_reset_wait = transition(
        source=wait,
        event=reset,
        target=start_state,
        actions=(clear,),
    )

    t_reset_finish = transition(
        source=finish,
        event=reset,
        target=start_state,
        actions=(clear,),
    )

    t_reset_start = transition(
        source=start_state,
        event=reset,
        target=start_state,
        actions=(clear,),
    )