from __future__ import annotations

from dataclasses import dataclass, field

from ciao import AutomatonContext, ControllerAutomaton, Emit, State, action, guard, provided_command, required_command, transition

from ..contracts import Edge, MAX_COLORS, Phase, Snapshot, StartInput


def parse_input(graph: str, max_colors: int) -> StartInput:
    if not isinstance(graph, str):
        raise ValueError('Входные данные должны быть строкой')
    try:
        edge_strs = [e.strip() for e in graph.split(',') if e.strip()]
        edges = []
        for e in edge_strs:
            parts = e.split('-')
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                raise ValueError(f'Неверное ребро: {e!r}')
            v1, v2 = (v.strip() for v in parts)
            edges.append(Edge(v1, v2))
    except ValueError as exc:
        raise ValueError(f'Неверная структура графа: {graph!r}') from exc
    try:
        max_colors = int(max_colors)
    except ValueError:
        raise ValueError(f'Неверное число цветов: {max_colors!r}') from None
    if max_colors < 1 or max_colors > MAX_COLORS:
        raise ValueError(
            f'Допустимое число цветов от 1 до {MAX_COLORS}, получилось {max_colors}')
    return StartInput(graph, max_colors)


@dataclass
class Context(AutomatonContext):
    edges: tuple = ()
    vertex_index: dict = None  # type: ignore[assignment]
    colors: list = field(default_factory=list)
    max_colors: int = 3
    used: int = 0
    error: str = ''
    tick_count: int = 0
    phase: str = Phase.IDLE


class SequentialColoringController(ControllerAutomaton[Context]):
    idle = State(initial=True)
    ready = State()
    checking = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def request_step(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @action(emit=continue_run)
    def schedule_check(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        parse_input(request.graph, request.max_colors)
        edges = tuple(Edge(*[v.strip() for v in e.split('-')])
                      for e in request.graph.split(',') if e.strip())
        ctx.edges = edges
        vertex_index = {}
        for edge in edges:
            for v in (edge.v1, edge.v2):
                if v not in vertex_index:
                    vertex_index[v] = len(vertex_index)
        ctx.vertex_index = vertex_index
        ctx.colors = [None for _ in range(len(vertex_index))]
        ctx.max_colors = request.max_colors
        ctx.used = 0
        ctx.error = ''
        ctx.tick_count = 0
        ctx.phase = Phase.RUNNING

    @action(text='раскрасить первую нераскрашенную вершину в минимальный доступный цвет')
    def apply_rule(self, ctx: Context) -> None:
        vertex_index = ctx.vertex_index
        colors = ctx.colors
        max_colors = ctx.max_colors
        for i, vertex in enumerate(vertex_index):
            if colors[i] is not None:
                continue
            used = set()
            for edge in ctx.edges:
                if vertex in (edge.v1, edge.v2):
                    neighbor = edge.v2 if vertex == edge.v1 else edge.v1
                    j = vertex_index[neighbor]
                    if colors[j] is not None:
                        used.add(colors[j])
            for color in range(1, max_colors + 1):
                if color not in used:
                    ctx.tick_count += 1
                    colors[i] = color
                    return
            ctx.tick_count += 1
            ctx.error = (
                f'Не хватает цветов для вершины {vertex}: ' 
                f'соседи используют {sorted(used)}, доступно {max_colors}')
            ctx.phase = Phase.COMPLETED
            return
        ctx.phase = Phase.COMPLETED

    @action
    def mark_completed(self, ctx: Context) -> None:
        ctx.phase = Phase.COMPLETED

    @action
    def clear(self, ctx: Context) -> None:
        ctx.edges = ()
        ctx.vertex_index = {}
        ctx.colors = []
        ctx.max_colors = 3
        ctx.used = 0
        ctx.error = ''
        ctx.tick_count = 0
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        colors = tuple((None if c is None else int(c) for c in ctx.colors))
        used = sum(1 for c in colors if c is not None)
        emit(Snapshot(ctx.edges, colors, used, ctx.error, ctx.tick_count, ctx.phase))

    @guard(text='раскраска не завершена')
    def running(self, ctx: Context) -> bool:
        return ctx.phase is Phase.RUNNING

    @guard(text='все вершины раскрашены')
    def finished(self, ctx: Context) -> bool:
        return ctx.phase is Phase.COMPLETED

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=publishing)
    on_step = transition(source=ready, event=request_step, actions=(schedule_check,), target=checking)
    on_tick = transition(source=checking, event=tick, guard=running, actions=(apply_rule, publish), target=publishing)
    on_final_tick = transition(source=checking, event=tick, otherwise=True, actions=(mark_completed, publish), target=publishing)
    on_reset_ready = transition(source=ready, event=reset, actions=(clear, publish), target=publishing)
    on_reset_completed = transition(source=completed, event=reset, actions=(clear, publish), target=publishing)
    on_ack_running = transition(source=publishing, event=draw_completed, guard=running, target=ready)
    on_ack_finished = transition(source=publishing, event=draw_completed, guard=finished, target=completed)
    on_ack_idle = transition(source=publishing, event=draw_completed, otherwise=True, target=idle)
