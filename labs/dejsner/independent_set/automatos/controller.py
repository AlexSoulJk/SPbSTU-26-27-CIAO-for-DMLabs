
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
    CalculationMode,
    SnapshotPhase,
    StartInput,
    SelectInput,
    SelectResult,
    RemoveInput,
    RemoveResult,
    GraphSnapshot,
)


@dataclass
class ControllerContext(AutomatonContext):
    p: int = 0

    A: list[list[int]] = field(default_factory=list)
    L: list[int] = field(default_factory=list)
    D: list[int] = field(default_factory=list)
    X: list[int] = field(default_factory=list)

    cnt: int = 0
    s: int = 0
    u: int = 0

    v: int = 1
    j: int = 1
    res: int = 0

    tick_count: int = 0
    view_tick_count: int = 0

    mode: CalculationMode = CalculationMode.STEP_BY_STEP


class Controller(ControllerAutomaton[ControllerContext]):

    start = State(initial=True)

    initV = State()
    initJ = State()

    while_loop = State()

    waitSel = State()
    waitRem = State()

    waitDraw = State()
    wait = State()
    waitEnd = State()

    ready = State()
    finish = State()

    @provided_command
    def init(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def next_step(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def ret_select(self, result: SelectResult) -> None: ...

    @provided_command
    def ret_remove(self, result: RemoveResult) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def select(self, request: SelectInput) -> None: ...

    @required_command
    def remove(self, request: RemoveInput) -> None: ...

    @required_command
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    # Guards

    @guard
    def has_vertex(self, ctx: ControllerContext) -> bool:
        return ctx.v <= ctx.p

    @guard
    def has_column(self, ctx: ControllerContext) -> bool:
        return ctx.j <= ctx.p

    @guard
    def graph_not_empty(self, ctx: ControllerContext) -> bool:
        return ctx.cnt > 0

    @guard
    def automatic_mode(self, ctx: ControllerContext) -> bool:
        return ctx.mode is CalculationMode.RUN_TO_COMPLETION

    @guard
    def selected_frame(self, ctx: ControllerContext) -> bool:
        return ctx.res == 1

    # Initialization

    @action
    def initialize(
        self,
        ctx: ControllerContext,
        request: StartInput,
    ) -> None:

        ctx.p = request.p
        ctx.mode = request.mode

        ctx.A = [[0] * (ctx.p + 1)]

        for row in request.A:
            ctx.A.append([0] + list(row))

        ctx.L = [0] + [1] * ctx.p
        ctx.D = [0] * (ctx.p + 1)
        ctx.X = [0] * (ctx.p + 1)

        ctx.cnt = ctx.p
        ctx.s = 0
        ctx.u = 0

        ctx.v = 1
        ctx.j = 1
        ctx.res = 0

        ctx.tick_count = 0
        ctx.view_tick_count = 0

    @action
    def count_tick(self, ctx: ControllerContext) -> None:
        ctx.tick_count += 1

    @action
    def initialize_column(self, ctx: ControllerContext) -> None:
        ctx.j = 1

    @action
    def calculate_degree(self, ctx: ControllerContext) -> None:
        ctx.D[ctx.v] += ctx.A[ctx.v][ctx.j]
        ctx.j += 1

    @action
    def next_vertex(self, ctx: ControllerContext) -> None:
        ctx.v += 1

    @action(emit=next_tick)
    def schedule_tick(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        emit()

    # Selector

    @action(emit=select)
    def request_selection(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:

        emit(
            SelectInput(
                p=ctx.p,
                L=tuple(ctx.L),
                D=tuple(ctx.D),
            )
        )

    @action
    def accept_selection(
        self,
        ctx: ControllerContext,
        result: SelectResult,
    ) -> None:

        ctx.u = result.u
        ctx.X[ctx.u] = 1
        ctx.s += 1
        ctx.res = 1

        ctx.tick_count += 2 * ctx.p + 1

    # Remover

    @action(emit=remove)
    def request_removal(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:

        emit(
            RemoveInput(
                p=ctx.p,
                u=ctx.u,
                A=tuple(tuple(row) for row in ctx.A),
                L=tuple(ctx.L),
                D=tuple(ctx.D),
                cnt=ctx.cnt,
            )
        )

    @action
    def accept_removal(
        self,
        ctx: ControllerContext,
        result: RemoveResult,
    ) -> None:

        removed = ctx.cnt - result.cnt

        ctx.L = list(result.L)
        ctx.D = list(result.D)
        ctx.cnt = result.cnt

        ctx.tick_count += (
            (2 * ctx.p + 1)
            + removed * (2 * ctx.p + 1)
        )

        ctx.res = 2

    # Visualization

    @action
    def mark_initial(self, ctx: ControllerContext) -> None:
        ctx.res = 0
        ctx.u = 0

    @action
    def mark_completed(self, ctx: ControllerContext) -> None:
        ctx.res = 3
        ctx.u = 0

    @action(emit=draw)
    def publish_snapshot(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:

        ctx.view_tick_count += 2

        phase = SnapshotPhase.RUNNING

        if ctx.res == 3:
            phase = SnapshotPhase.COMPLETED

        emit(
            GraphSnapshot(
                A=tuple(tuple(row) for row in ctx.A),
                L=tuple(ctx.L),
                D=tuple(ctx.D),
                X=tuple(ctx.X),
                u=ctx.u,
                res=ctx.res,
                cnt=ctx.cnt,
                s=ctx.s,
                tick_count=ctx.tick_count,
                view_tick_count=(
                    ctx.tick_count + ctx.view_tick_count
                ),
                phase=phase,
            )
        )

    # Initialization transitions

    on_start = transition(
        source=start,
        event=init,
        actions=(initialize, schedule_tick),
        target=initV,
    )

    on_init_vertex = transition(
        source=initV,
        event=tick,
        guard=has_vertex,
        actions=(
            count_tick,
            initialize_column,
            schedule_tick,
        ),
        target=initJ,
    )

    on_init_vertex_end = transition(
        source=initV,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            mark_initial,
            publish_snapshot,
        ),
        target=waitDraw,
    )

    on_init_column = transition(
        source=initJ,
        event=tick,
        guard=has_column,
        actions=(
            count_tick,
            calculate_degree,
            schedule_tick,
        ),
        target=initJ,
    )

    on_init_column_end = transition(
        source=initJ,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            next_vertex,
            schedule_tick,
        ),
        target=initV,
    )

    # Main loop

    on_while = transition(
        source=while_loop,
        event=tick,
        guard=graph_not_empty,
        actions=(
            count_tick,
            request_selection,
        ),
        target=waitSel,
    )

    on_while_end = transition(
        source=while_loop,
        event=tick,
        otherwise=True,
        actions=(
            count_tick,
            mark_completed,
            publish_snapshot,
        ),
        target=waitEnd,
    )

    # Selection and removal

    on_selection = transition(
        source=waitSel,
        event=ret_select,
        actions=(
            accept_selection,
            publish_snapshot,
        ),
        target=wait,
    )

    on_removal = transition(
        source=waitRem,
        event=ret_remove,
        actions=(
            accept_removal,
            publish_snapshot,
        ),
        target=waitDraw,
    )

    # After drawing initial or removed frame

    on_draw_automatic = transition(
        source=waitDraw,
        event=ret_comp,
        guard=automatic_mode,
        actions=(schedule_tick,),
        target=while_loop,
    )

    on_draw_step = transition(
        source=waitDraw,
        event=ret_comp,
        otherwise=True,
        target=ready,
    )

    # After drawing selected vertex

    on_selected_automatic = transition(
        source=wait,
        event=ret_comp,
        guard=automatic_mode,
        actions=(request_removal,),
        target=waitRem,
    )

    on_selected_step = transition(
        source=wait,
        event=ret_comp,
        otherwise=True,
        target=ready,
    )

    # Manual step

    on_next_remove = transition(
        source=ready,
        event=next_step,
        guard=selected_frame,
        actions=(request_removal,),
        target=waitRem,
    )

    on_next_select = transition(
        source=ready,
        event=next_step,
        otherwise=True,
        actions=(schedule_tick,),
        target=while_loop,
    )

    # Completion

    on_completed = transition(
        source=waitEnd,
        event=ret_comp,
        target=finish,
    )

    on_reset_completed = transition(
        source=finish,
        event=reset,
        target=start,
    )

    on_reset_running = transition(
        source=ready,
        event=reset,
        target=start,
    )


__all__ = ["ControllerContext", "Controller"]
