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

from ..contracts import CalculationMode, SetSnapshot, SnapshotPhase, StartInput


def is_y_independent(y: list[int], k: int, e: list[list[bool]]) -> bool:
    flag = True
    for i in range(k):
        for j in range(i, k):
            if e[y[i]][y[j]]:
                flag = False
    return flag


@dataclass
class MaxSetContext(AutomatonContext):

    n: int = 0
    edges: tuple[tuple[int, int], ...] = ()
    matrix: list[list[bool]] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    mask: int = 0
    y: list[int] = field(default_factory=list)
    flag: bool = True
    m: int = 0
    x: list[int] = field(default_factory=list)
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class MaxSetController(ControllerAutomaton[MaxSetContext]):

    idle = State(initial=True)
    running_step = State()
    running_all = State()
    publishing = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command(text="публикует доменный снимок")
    def draw(self, snapshot: SetSnapshot) -> None: ...

    @required_command(text="планирует следующий вычислительный шаг")
    def continue_run(self) -> None: ...

    @guard(text="n <= 0, перебирать нечего")
    def empty_request(self, ctx: MaxSetContext, request: StartInput) -> bool:
        return request.n <= 0

    @guard(text="режим пошаговый")
    def step_request(self, ctx: MaxSetContext, request: StartInput) -> bool:
        return request.n > 0 and request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="после текущей маски есть следующая (mask + 1 < 2^n)")
    def has_more_after_current(self, ctx: MaxSetContext) -> bool:
        return ctx.mask + 1 < 2**ctx.n

    @guard(text="ожидается продолжение пошагового режима")
    def pending_running(self, ctx: MaxSetContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @guard(text="ожидается завершение")
    def pending_completed(self, ctx: MaxSetContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.COMPLETED

    @action
    def initialize(self, ctx: MaxSetContext, request: StartInput) -> None:
        ctx.n = max(request.n, 0)
        ctx.edges = request.edges
        ctx.matrix = [[False] * ctx.n for _ in range(ctx.n)]
        for a, b in request.edges:
            if 0 <= a < ctx.n and 0 <= b < ctx.n:
                ctx.matrix[a][b] = ctx.matrix[b][a] = True
        ctx.mode = request.mode
        ctx.mask = ctx.m = 0
        ctx.y, ctx.x, ctx.flag = [], [], True
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(text="Y := {i : mask & (1<<i)}; flag := isYIndependent; обновить m, X; mask++")
    def process_mask(self, ctx: MaxSetContext) -> None:
        y: list[int] = []
        for i in range(ctx.n):
            if ctx.mask & (1 << i):
                y.append(i)
        k = len(y)
        ctx.y = y
        ctx.flag = is_y_independent(y, k, ctx.matrix)
        if ctx.flag and k > ctx.m:
            ctx.m = k
            ctx.x = list(y)
        ctx.mask += 1

    @action
    def mark_running(self, ctx: MaxSetContext) -> None:
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: MaxSetContext) -> None:
        ctx.pending_phase = SnapshotPhase.COMPLETED

    @action
    def reset_progress(self, ctx: MaxSetContext) -> None:
        ctx.mask = ctx.m = 0
        ctx.y, ctx.x, ctx.flag = [], [], True
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: MaxSetContext, emit: Emit) -> None:
        emit(
            SetSnapshot(
                ctx.n,
                ctx.edges,
                ctx.mask,
                tuple(ctx.y),
                ctx.flag,
                ctx.m,
                tuple(ctx.x),
                ctx.pending_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: MaxSetContext, emit: Emit) -> None:
        emit()

    on_empty_start = transition(
        source=idle,
        event=start,
        guard=empty_request,
        actions=(initialize, mark_completed, publish_snapshot),
        target=publishing,
    )
    on_step_start = transition(
        source=idle,
        event=start,
        guard=step_request,
        actions=(initialize,),
        target=running_step,
    )
    on_automatic_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(initialize, schedule_next),
        target=running_all,
    )
    on_step_tick = transition(
        source=running_step,
        event=tick,
        guard=has_more_after_current,
        actions=(process_mask, mark_running, publish_snapshot),
        target=publishing,
    )
    on_last_step_tick = transition(
        source=running_step,
        event=tick,
        otherwise=True,
        actions=(process_mask, mark_completed, publish_snapshot),
        target=publishing,
    )
    on_automatic_tick = transition(
        source=running_all,
        event=tick,
        guard=has_more_after_current,
        actions=(process_mask, schedule_next),
        target=running_all,
    )
    on_last_automatic_tick = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(process_mask, mark_completed, publish_snapshot),
        target=publishing,
    )
    on_running_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_running,
        target=running_step,
    )
    on_completed_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_completed,
        target=completed,
    )
    on_idle_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        otherwise=True,
        target=idle,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress, publish_snapshot),
        target=publishing,
    )
    on_finish = transition(source=completed, event=finish, target=done)


__all__ = ["MaxSetContext", "MaxSetController", "is_y_independent"]