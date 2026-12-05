"""Warshall Controller implemented with the actual declarative CIAO API.

Three nested loops are three stable states (for_i, for_j, for_k).
Each evaluation of a loop guard consumes one Controller.tick.
After each cell update, Controller waits for the View acknowledgement.
"""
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

from ..contracts import Matrix, RunMode, StartInput, WarshallSnapshot


@dataclass
class WarshallContext(AutomatonContext):
    original: Matrix = ()
    closure: list[list[int]] = field(default_factory=list)
    mode: RunMode = RunMode.STEP
    n: int = 0
    i: int = 1
    j: int = 1
    k: int = 1
    checked: int = 0
    added: int = 0
    controller_ticks: int = 0
    finished: bool = False
    last_i: int | None = None
    last_j: int | None = None
    last_k: int | None = None


class WarshallController(ControllerAutomaton[WarshallContext]):
    idle = State(initial=True)
    for_i = State()
    for_j = State()
    for_k = State()
    wait_view = State()
    paused = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def next_step(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command
    def draw(self, snapshot: WarshallSnapshot) -> None: ...

    @required_command(text="следующий вычислительный переход")
    def continue_run(self) -> None: ...

    @required_command(text="можно начать новый запуск")
    def restart_ready(self) -> None: ...

    @required_command(text="можно выполнить следующий шаг")
    def step_ready(self) -> None: ...

    @guard(text="i <= n")
    def has_i(self, ctx: WarshallContext) -> bool:
        return ctx.i <= ctx.n

    @guard(text="j <= n")
    def has_j(self, ctx: WarshallContext) -> bool:
        return ctx.j <= ctx.n

    @guard(text="k <= n")
    def has_k(self, ctx: WarshallContext) -> bool:
        return ctx.k <= ctx.n

    @guard(text="это заключительная отрисовка")
    def final_frame(self, ctx: WarshallContext) -> bool:
        return ctx.finished

    @guard(text="автоматический режим и вычисление не завершено")
    def automatic(self, ctx: WarshallContext) -> bool:
        # В финальном кадре finished=True. Иначе в автоматическом режиме
        # одновременно сработают final_frame и automatic (AmbiguousTransitionError).
        return not ctx.finished and ctx.mode is RunMode.AUTOMATIC

    @action
    def initialize(self, ctx: WarshallContext, request: StartInput) -> None:
        n = len(request.matrix)
        if not (1 <= n <= 12) or any(len(row) != n for row in request.matrix):
            raise ValueError("Ожидается квадратная матрица размером 1..12")
        if any(value not in (0, 1) for row in request.matrix for value in row):
            raise ValueError("Матрица должна содержать только 0 и 1")
        ctx.original = request.matrix
        ctx.closure = [list(row) for row in request.matrix]
        ctx.mode = request.mode
        ctx.n = n
        ctx.i = ctx.j = ctx.k = 1
        ctx.checked = ctx.added = ctx.controller_ticks = 0
        ctx.finished = False
        ctx.last_i = ctx.last_j = ctx.last_k = None

    @action
    def begin_i(self, ctx: WarshallContext) -> None:
        ctx.controller_ticks += 1
        ctx.j = 1

    @action
    def end_i(self, ctx: WarshallContext) -> None:
        ctx.controller_ticks += 1
        ctx.finished = True

    @action
    def begin_j(self, ctx: WarshallContext) -> None:
        ctx.controller_ticks += 1
        ctx.k = 1

    @action
    def end_j(self, ctx: WarshallContext) -> None:
        ctx.controller_ticks += 1
        ctx.i += 1

    @action
    def update_cell(self, ctx: WarshallContext) -> None:
        # Indices follow the lecture's 1-based (i, j, k) convention.
        ctx.controller_ticks += 1
        a, b, mid = ctx.j - 1, ctx.k - 1, ctx.i - 1
        previous = ctx.closure[a][b]
        ctx.closure[a][b] = int(
            bool(previous or (ctx.closure[a][mid] and ctx.closure[mid][b]))
        )
        if not previous and ctx.closure[a][b]:
            ctx.added += 1
        ctx.checked += 1
        ctx.last_i, ctx.last_j, ctx.last_k = ctx.i, ctx.j, ctx.k

    @action
    def end_k(self, ctx: WarshallContext) -> None:
        ctx.controller_ticks += 1
        ctx.j += 1

    @action
    def advance_k(self, ctx: WarshallContext) -> None:
        ctx.k += 1

    @action(emit=continue_run)
    def schedule_next(self, ctx: WarshallContext, emit: Emit) -> None:
        emit()

    @action(emit=restart_ready)
    def notify_restart_ready(self, ctx: WarshallContext, emit: Emit) -> None:
        # Внешнюю кнопку включаем ТОЛЬКО после завершения перехода wait_view -> completed.
        emit()

    @action(emit=step_ready)
    def notify_step_ready(self, ctx: WarshallContext, emit: Emit) -> None:
        # Аналогично: разрешаем нажатие "Шаг" лишь после wait_view -> paused.
        emit()

    @action(emit=draw)
    def publish(self, ctx: WarshallContext, emit: Emit) -> None:
        emit(
            WarshallSnapshot(
                original=ctx.original,
                closure=tuple(tuple(row) for row in ctx.closure),
                intermediate=ctx.last_i,
                row=ctx.last_j,
                column=ctx.last_k,
                checked=ctx.checked,
                added=ctx.added,
                controller_ticks=ctx.controller_ticks,
                finished=ctx.finished,
            )
        )

    on_start = transition(
        source=idle, event=start, actions=(initialize, schedule_next), target=for_i
    )
    on_restart = transition(
        source=completed, event=start, actions=(initialize, schedule_next), target=for_i
    )
    on_i_valid = transition(
        source=for_i, event=tick, guard=has_i,
        actions=(begin_i, schedule_next), target=for_j,
    )
    on_i_finished = transition(
        source=for_i, event=tick, otherwise=True,
        actions=(end_i, publish), target=wait_view,
    )
    on_j_valid = transition(
        source=for_j, event=tick, guard=has_j,
        actions=(begin_j, schedule_next), target=for_k,
    )
    on_j_finished = transition(
        source=for_j, event=tick, otherwise=True,
        actions=(end_j, schedule_next), target=for_i,
    )
    on_k_valid = transition(
        source=for_k, event=tick, guard=has_k,
        actions=(update_cell, publish), target=wait_view,
    )
    on_k_finished = transition(
        source=for_k, event=tick, otherwise=True,
        actions=(end_k, schedule_next), target=for_j,
    )
    on_final_draw = transition(
        source=wait_view, event=draw_completed, guard=final_frame,
        actions=(notify_restart_ready,), target=completed,
    )
    on_auto_draw = transition(
        source=wait_view, event=draw_completed, guard=automatic,
        actions=(advance_k, schedule_next), target=for_k,
    )
    on_step_draw = transition(
        source=wait_view, event=draw_completed, otherwise=True,
        actions=(notify_step_ready,), target=paused,
    )
    on_next = transition(
        source=paused, event=next_step,
        actions=(advance_k, schedule_next), target=for_k,
    )


__all__ = ["WarshallController", "WarshallContext"]
