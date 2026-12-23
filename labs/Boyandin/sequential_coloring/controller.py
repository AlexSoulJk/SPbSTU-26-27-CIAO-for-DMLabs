from __future__ import annotations
from dataclasses import dataclass, field
from ciao import AutomatonContext, ControllerAutomaton, Emit, State, action, guard, provided_command, required_command, transition

@dataclass(frozen=True)
class StartInput:
    graph: str = ''
    max_colors: int = 3

class Edge:

    def __init__(self, v1: str, v2: str):
        self.v1 = v1
        self.v2 = v2

    def __repr__(self):
        return f'{self.v1}-{self.v2}'

def parse_input(graph: str, max_colors: int) -> StartInput:
    if not isinstance(graph, str):
        raise ValueError('Входные данные должны быть строкой')
    try:
        edge_strs = [e.strip() for e in graph.split(',') if e.strip()]
        edges = []
        for e in edge_strs:
            parts = e.split('-')
            if len(parts) != 2 or not parts[0].strip() or (not parts[1].strip()):
                raise ValueError(f'Неверное ребро: {e!r}')
            v1, v2 = (v.strip() for v in parts)
            edges.append(Edge(v1, v2))
    except ValueError as exc:
        raise ValueError(f'Неверная структура графа: {graph!r}') from exc
    try:
        max_colors = int(max_colors)
    except ValueError:
        raise ValueError(f'Неверное число цветов: {max_colors!r}')
    if max_colors < 1 or max_colors > 20:
        raise ValueError(f'Допустимое число цветов от 1 до 20, получилось {max_colors}')
    return StartInput(graph, max_colors)

class Phase:
    IDLE = 'idle'
    RUNNING = 'running'
    COMPLETED = 'completed'

@dataclass(frozen=True)
class Snapshot:
    edges: tuple = ()
    colors: tuple = ()
    used: int = 0
    phase: str = Phase.IDLE

@dataclass
class Context(AutomatonContext):
    edges: tuple = ()
    colors: tuple = ()
    max_colors: int = 3
    used: int = 0
    phase: str = Phase.IDLE

    def next_color(self, vertex: str) -> int:
        used = {c for e in self.edges if vertex in (e.v1, e.v2) and c is not None}
        for color in range(1, self.max_colors + 1):
            if color not in used:
                return color
        return -1

class SequentialColoringController(ControllerAutomaton[Context]):
    idle = State(initial=True)
    ready = State()
    checking = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None:
        ...

    @provided_command
    def request_step(self) -> None:
        ...

    @provided_command
    def tick(self) -> None:
        ...

    @provided_command
    def reset(self) -> None:
        ...

    @provided_command
    def draw_completed(self) -> None:
        ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None:
        ...

    @required_command
    def continue_run(self) -> None:
        ...

    @action(emit=continue_run)
    def schedule_check(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        ctx.edges = [Edge(*[v.strip() for v in e.split('-')]) for e in request.graph.split(',') if e.strip()]
        ctx.max_colors = request.max_colors
        vertices = []
        vertex_index = {}
        for edge in ctx.edges:
            for v in (edge.v1, edge.v2):
                if v not in vertex_index:
                    vertex_index[v] = len(vertices)
                    vertices.append(v)
        ctx.vertex_index = vertex_index
        ctx.colors = [None for _ in range(len(vertices))]
        ctx.used = 0
        ctx.phase = Phase.RUNNING

    @action(text='раскрасить первую нераскрашенную вершину в минимальный доступный цвет')
    def apply_rule(self, ctx: Context) -> None:
        colored = [i for i, c in enumerate(ctx.colors) if c is not None]
        for i, vertex in enumerate(ctx.vertex_index):
            if i in colored:
                continue
            used_colors = set()
            for edge in ctx.edges:
                if vertex in (edge.v1, edge.v2):
                    idx = ctx.edges.index(edge)
                    c = ctx.colors[idx]
                    if c is not None:
                        used_colors.add(c)
            for color in range(1, ctx.max_colors + 1):
                if color not in used_colors:
                    ctx.colors[i] = color
                    break
            else:
                ctx.phase = Phase.COMPLETED
                return
        if all((c is not None for c in ctx.colors)):
            ctx.phase = Phase.COMPLETED

    @action
    def mark_completed(self, ctx: Context) -> None:
        ctx.phase = Phase.COMPLETED

    @action
    def clear(self, ctx: Context) -> None:
        ctx.edges = ()
        ctx.colors = ()
        ctx.used = 0
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        colors = tuple((None if c is None else int(c) for c in ctx.colors))
        used = sum((1 for c in colors if c is not None))
        emit(Snapshot(ctx.edges, colors, used, ctx.phase))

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