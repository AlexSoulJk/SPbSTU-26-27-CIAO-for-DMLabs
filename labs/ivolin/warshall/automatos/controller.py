"""Warshall Controller implemented with the actual declarative CIAO API."""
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
    """Локальное состояние Controller: циклы, матрица и счётчики tick."""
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
    """Декларативный CIAO-автомат трёх циклов алгоритма Уоршалла."""
    idle = State(initial=True)
    for_i = State()
    for_j = State()
    for_k = State()
    wait_view = State()
    paused = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None:
        """Принимает команду начала вычисления с исходными параметрами."""
        ...
    @provided_command
    def tick(self) -> None:
        """Принимает событие одного вычислительного перехода автомата."""
        ...
    @provided_command
    def next_step(self) -> None:
        """Принимает команду продолжить остановленный вычислительный автомат."""
        ...
    @provided_command
    def draw_completed(self) -> None:
        """Сообщает Controller, что View завершил показ кадра."""
        ...
    @required_command
    def draw(self, snapshot: WarshallSnapshot) -> None:
        """Принимает или передаёт снимок модели для визуализации."""
        ...
    @required_command(text="следующий вычислительный переход")
    def continue_run(self) -> None:
        """Планирует очередное вычислительное событие Controller.tick."""
        ...
    @required_command(text="можно начать новый запуск")
    def restart_ready(self) -> None:
        """Передаёт разрешение начать новый запуск после завершения."""
        ...
    @required_command(text="можно выполнить следующий шаг")
    def step_ready(self) -> None:
        """Передаёт разрешение выполнить следующий ручной шаг."""
        ...
    @guard(text="i <= n")
    def has_i(self, ctx: WarshallContext) -> bool:
        """Проверяет верхнюю границу внешнего цикла."""
        return ctx.i <= ctx.n

    @guard(text="j <= n")
    def has_j(self, ctx: WarshallContext) -> bool:
        """Проверяет верхнюю границу среднего цикла."""
        return ctx.j <= ctx.n

    @guard(text="k <= n")
    def has_k(self, ctx: WarshallContext) -> bool:
        """Проверяет верхнюю границу внутреннего цикла."""
        return ctx.k <= ctx.n

    @guard(text="это заключительная отрисовка")
    def final_frame(self, ctx: WarshallContext) -> bool:
        """Определяет, что последний кадр уже содержит итог вычисления."""
        return ctx.finished

    @guard(text="автоматический режим и вычисление не завершено")
    def automatic(self, ctx: WarshallContext) -> bool:
        # В финальном кадре finished=True. Иначе в автоматическом режиме
        # одновременно сработают final_frame и automatic (AmbiguousTransitionError).
        """Разрешает автопродолжение только до последнего кадра."""
        return not ctx.finished and ctx.mode is RunMode.AUTOMATIC

    @action
    def initialize(self, ctx: WarshallContext, request: StartInput) -> None:
        """Создаёт начальное состояние вычисления и сбрасывает счётчики."""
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
        """Учитывает переход внешнего цикла и инициализирует средний индекс."""
        ctx.controller_ticks += 1
        ctx.j = 1

    @action
    def end_i(self, ctx: WarshallContext) -> None:
        """Завершает внешний цикл и помечает результат готовым."""
        ctx.controller_ticks += 1
        ctx.finished = True

    @action
    def begin_j(self, ctx: WarshallContext) -> None:
        """Учитывает переход среднего цикла и обнуляет внутренний индекс."""
        ctx.controller_ticks += 1
        ctx.k = 1

    @action
    def end_j(self, ctx: WarshallContext) -> None:
        """Завершает проход среднего цикла и сдвигает внешний индекс."""
        ctx.controller_ticks += 1
        ctx.i += 1

    @action
    def update_cell(self, ctx: WarshallContext) -> None:
        # Indices follow the lecture's 1-based (i, j, k) convention.
        """Вычисляет очередной элемент транзитивного замыкания и счётчики."""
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
        """Учитывает выход внутреннего цикла и переходит к следующей строке."""
        ctx.controller_ticks += 1
        ctx.j += 1

    @action
    def advance_k(self, ctx: WarshallContext) -> None:
        """Передвигает внутренний индекс после подтверждения кадра."""
        ctx.k += 1

    @action(emit=continue_run)
    def schedule_next(self, ctx: WarshallContext, emit: Emit) -> None:
        """Планирует дальнейший вычислительный переход через CIAO Runtime."""
        emit()

    @action(emit=restart_ready)
    def notify_restart_ready(self, ctx: WarshallContext, emit: Emit) -> None:
        """Разрешает новый запуск лишь после завершения последнего кадра."""
        emit()

    @action(emit=step_ready)
    def notify_step_ready(self, ctx: WarshallContext, emit: Emit) -> None:
        """Разрешает следующий шаг только после входа в paused."""
        emit()

    @action(emit=draw)
    def publish(self, ctx: WarshallContext, emit: Emit) -> None:
        """Создаёт снимок состояния и передаёт его в View."""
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
