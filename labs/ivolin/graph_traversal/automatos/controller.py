"""Декларативный CIAO Controller для BFS/DFS. Не вызывает Runtime и UI."""
from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, Emits, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import RunMode, StartInput, TraversalKind, TraversalSnapshot
from ..model import Graph


@dataclass
class TraversalContext(AutomatonContext):
    """Хранит изменяемое состояние Controller во время обхода."""
    graph: Graph | None = None
    start_vertex: int = 1
    kind: TraversalKind = TraversalKind.BFS
    mode: RunMode = RunMode.STEP
    marks: list[int | None] = field(default_factory=list)
    t: list[int] = field(default_factory=list)
    l: int = 1
    r: int = 1
    i: int = 1
    k: int = 0
    u: int | None = None
    w: int | None = None
    order: list[int] = field(default_factory=list)
    processed: list[int] = field(default_factory=list)
    controller_ticks: int = 0
    message: str = ""
    finished: bool = False


class TraversalController(ControllerAutomaton[TraversalContext]):
    """Задаёт состояния, охранные условия и переходы BFS/DFS."""
    idle = State(initial=True)
    initialize_marks = State()
    neighbors = State()
    check_neighbor = State()
    until = State()
    wait_view = State()
    paused = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None:
        """Принимает параметры нового обхода от View."""
        ...

    @provided_command
    def tick(self) -> None:
        """Запускает один вычислительный переход Controller."""
        ...

    @provided_command
    def next_step(self) -> None:
        """Продолжает обход по команде пользователя."""
        ...

    @provided_command
    def draw_completed(self) -> None:
        """Принимает подтверждение отображения кадра."""
        ...

    @required_command
    def draw(self, snapshot: TraversalSnapshot) -> None:
        """Посылает View снимок модели для отображения."""
        ...

    @required_command
    def complete(self, snapshot: TraversalSnapshot) -> None:
        """Посылает финальный снимок без ожидания подтверждения."""
        ...

    @required_command
    def continue_run(self) -> None:
        """Запрашивает следующий внутренний tick Controller."""
        ...

    @required_command
    def restart_ready(self) -> None:
        """Уведомляет View о готовности нового запуска."""
        ...

    @required_command
    def step_ready(self) -> None:
        """Уведомляет View о готовности следующего шага."""
        ...

    @guard(text="i <= p")
    def more_marks(self, ctx: TraversalContext) -> bool:
        """Проверяет, остались ли непроинициализированные метки вершин."""
        return ctx.graph is not None and ctx.i <= ctx.graph.p

    @guard(text="k < first[u+1]")
    def has_neighbor(self, ctx: TraversalContext) -> bool:
        """Проверяет, остался ли непроверенный сосед текущей вершины."""
        return (ctx.graph is not None and ctx.u is not None and
                ctx.k < ctx.graph.first[ctx.u + 1])

    @guard(text="x[w] = 0")
    def unseen(self, ctx: TraversalContext) -> bool:
        """Определяет, встречалась ли соседняя вершина ранее."""
        return ctx.w is not None and ctx.marks[ctx.w] == 0

    @guard(text="T не пуста")
    def has_frontier(self, ctx: TraversalContext) -> bool:
        """Проверяет наличие вершины в очереди BFS или стеке DFS."""
        return ctx.l < ctx.r

    @guard(text="автоматический режим")
    def automatic(self, ctx: TraversalContext) -> bool:
        """Разрешает автоматическое продолжение незавершённого обхода."""
        return not ctx.finished and ctx.mode is RunMode.AUTOMATIC

    @action
    def setup(self, ctx: TraversalContext, request: StartInput) -> None:
        """Проверяет запуск и сбрасывает математические счётчики и структуры."""
        graph = Graph.from_edges(request.vertices, request.edges)
        if type(request.start_vertex) is not int or not 1 <= request.start_vertex <= graph.p:
            raise ValueError("Начальная вершина должна быть из диапазона 1..p")
        if not isinstance(request.kind, TraversalKind):
            raise ValueError("Тип обхода: BFS или DFS")
        if not isinstance(request.mode, RunMode):
            raise ValueError("Режим: пошаговый или автоматический")
        ctx.graph = graph
        ctx.start_vertex = request.start_vertex
        ctx.kind = request.kind
        ctx.mode = request.mode
        ctx.marks = [None] * (graph.p + 1)
        ctx.t = [0] * (graph.p + 1)
        ctx.i = ctx.l = ctx.r = 1
        ctx.k = 0
        ctx.u = ctx.w = None
        ctx.order.clear()
        ctx.processed.clear()
        ctx.controller_ticks = 0
        ctx.finished = False
        ctx.message = "Проверяем и инициализируем метки"

    @action
    def clear_mark(self, ctx: TraversalContext) -> None:
        """Обнуляет метку очередной вершины и сдвигает счётчик."""
        ctx.controller_ticks += 1
        ctx.marks[ctx.i] = 0
        ctx.i += 1
        ctx.message = f"Инициализация метки x[{ctx.i-1}] = 0"

    @staticmethod
    def _push(ctx: TraversalContext, vertex: int) -> None:
        """Добавляет вершину в T и сразу ставит метку, исключая повторное добавление."""
        ctx.t[ctx.r] = vertex
        ctx.r += 1
        ctx.marks[vertex] = 1

    @staticmethod
    def _pop(ctx: TraversalContext) -> None:
        """Извлекает слева для BFS или справа для DFS, готовит список соседей."""
        if ctx.kind is TraversalKind.BFS:
            ctx.u = ctx.t[ctx.l]
            ctx.l += 1
        else:
            ctx.r -= 1
            ctx.u = ctx.t[ctx.r]
        ctx.order.append(ctx.u)
        ctx.w = None
        assert ctx.graph is not None
        ctx.k = ctx.graph.first[ctx.u]
        ctx.message = f"Извлечена вершина {ctx.u}; View.draw"

    @action
    def start_traversal(self, ctx: TraversalContext) -> None:
        """Завершает инициализацию и выбирает первую вершину."""
        ctx.controller_ticks += 1
        self._push(ctx, ctx.start_vertex)
        self._pop(ctx)

    @action
    def pick_neighbor(self, ctx: TraversalContext) -> None:
        """Считывает следующего соседа из компактного массива смежности."""
        ctx.controller_ticks += 1
        assert ctx.graph is not None
        ctx.w = ctx.graph.adj[ctx.k]
        ctx.k += 1
        ctx.message = f"Просматриваем соседа {ctx.w} вершины {ctx.u}"

    @action
    def mark_neighbor(self, ctx: TraversalContext) -> None:
        """Отмечает нового соседа и помещает его в очередь или стек."""
        ctx.controller_ticks += 1
        assert ctx.w is not None
        self._push(ctx, ctx.w)
        ctx.message = f"Вершина {ctx.w} открыта; добавлена в T"

    @action
    def skip_neighbor(self, ctx: TraversalContext) -> None:
        """Фиксирует пропуск уже обнаруженного соседа."""
        ctx.controller_ticks += 1
        ctx.message = f"Вершина {ctx.w} уже отмечена"

    @action
    def end_neighbors(self, ctx: TraversalContext) -> None:
        """Завершает просмотр соседей и помечает вершину обработанной."""
        ctx.controller_ticks += 1
        assert ctx.u is not None
        ctx.processed.append(ctx.u)
        ctx.w = None
        ctx.message = f"Соседи {ctx.u} просмотрены"

    @action
    def pop_next(self, ctx: TraversalContext) -> None:
        """Выбирает очередную вершину для обработки."""
        ctx.controller_ticks += 1
        self._pop(ctx)

    @action
    def finish_traversal(self, ctx: TraversalContext) -> None:
        """Фиксирует окончание обхода при пустой очереди или стеке."""
        ctx.controller_ticks += 1
        ctx.finished = True
        ctx.u = ctx.w = None
        ctx.message = "Очередь/стек опустел; обход завершён"

    @action(emit=continue_run)
    def schedule_next(self, ctx: TraversalContext, emit: Emit) -> None:
        """Посылает самому Controller команду продолжения tick."""
        emit()

    @action(emit=step_ready)
    def notify_step(self, ctx: TraversalContext, emit: Emit) -> None:
        """Сообщает View, что можно нажать кнопку следующего шага."""
        emit()

    @action(emit=restart_ready)
    def notify_restart(self, ctx: TraversalContext, emit: Emit) -> None:
        """Сообщает View о возможности нового запуска."""
        emit()

    @staticmethod
    def _snapshot(ctx: TraversalContext) -> TraversalSnapshot:
        """Собирает неизменяемое представление состояния для View."""
        assert ctx.graph is not None
        return TraversalSnapshot(
            vertices=ctx.graph.p,
            edges=ctx.graph.edges,
            kind=ctx.kind,
            current=ctx.u,
            neighbor=ctx.w,
            frontier=tuple(ctx.t[ctx.l:ctx.r]),
            marks=tuple(ctx.marks[1:]),
            order=tuple(ctx.order),
            processed=tuple(ctx.processed),
            l=ctx.l, r=ctx.r, i=ctx.i,
            k=ctx.k if ctx.u is not None else None,
            controller_ticks=ctx.controller_ticks,
            message=ctx.message,
            finished=ctx.finished,
        )

    @action(emit=draw)
    def publish(self, ctx: TraversalContext, emit: Emit) -> None:
        """Передаёт снимок модели в View на визуализацию."""
        emit(self._snapshot(ctx))

    @action(emits=(complete, restart_ready))
    def publish_finished(self, ctx: TraversalContext, emits: Emits) -> None:
        """Передаёт финальный снимок и сигнал разрешения нового запуска."""
        emits[self.complete](self._snapshot(ctx))
        emits[self.restart_ready]()

    on_start = transition(source=idle, event=start, actions=(setup, schedule_next), target=initialize_marks)
    on_restart = transition(source=completed, event=start, actions=(setup, schedule_next), target=initialize_marks)

    on_init_mark = transition(
        source=initialize_marks, event=tick, guard=more_marks,
        actions=(clear_mark, schedule_next), target=initialize_marks,
    )
    on_init_done = transition(
        source=initialize_marks, event=tick, otherwise=True,
        actions=(start_traversal, publish), target=wait_view,
    )
    on_neighbor = transition(
        source=neighbors, event=tick, guard=has_neighbor,
        actions=(pick_neighbor, schedule_next), target=check_neighbor,
    )
    on_neighbor_done = transition(
        source=neighbors, event=tick, otherwise=True,
        actions=(end_neighbors, schedule_next), target=until,
    )
    on_unseen = transition(
        source=check_neighbor, event=tick, guard=unseen,
        actions=(mark_neighbor, schedule_next), target=neighbors,
    )
    on_seen = transition(
        source=check_neighbor, event=tick, otherwise=True,
        actions=(skip_neighbor, schedule_next), target=neighbors,
    )
    on_more = transition(
        source=until, event=tick, guard=has_frontier,
        actions=(pop_next, publish), target=wait_view,
    )
    on_finish = transition(
        source=until, event=tick, otherwise=True,
        actions=(finish_traversal, publish_finished), target=completed,
    )
    on_auto_ack = transition(
        source=wait_view, event=draw_completed, guard=automatic,
        actions=(schedule_next,), target=neighbors,
    )
    on_step_ack = transition(
        source=wait_view, event=draw_completed, otherwise=True,
        actions=(notify_step,), target=paused,
    )
    on_next = transition(
        source=paused, event=next_step,
        actions=(schedule_next,), target=neighbors,
    )


__all__ = ["TraversalContext", "TraversalController"]
