"""Controller: пошаговые проверки троек (k, i, j) алгоритма Флойда - Уоршелла."""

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
    CellCheck,
    FloydFrame,
    FramePhase,
    StartRequest,
    Weight,
)
from ..model import initialize_distances, initialize_predecessors


@dataclass(slots=True)
class ControllerContext(AutomatonContext):
    """Рабочая матрица, индексы вложенных циклов и последний снимок."""

    distances: list[list[Weight]] = field(default_factory=list)
    predecessors: list[list[int | None]] = field(default_factory=list)
    size: int = 0
    via: int = 0
    source: int = 0
    target: int = 0
    checks_done: int = 0
    phase: FramePhase = FramePhase.RESET
    check: CellCheck | None = None
    negative_vertices: tuple[int, ...] = ()


class FloydController(ControllerAutomaton[ControllerContext]):
    """Выполняет одну проверку D[i, j] через k за один вызов step."""

    ready = State(initial=True)
    displaying = State()
    paused = State()
    completed = State()

    @provided_command
    def start(self, request: StartRequest) -> None: ...

    @provided_command
    def step(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command(text="передать снимок матрицы расстояний")
    def send_frame(self, frame: FloydFrame) -> None: ...

    @guard(text="матрица обработана: найден отрицательный цикл или все проверки завершены")
    def is_terminal(self, ctx: ControllerContext) -> bool:
        return ctx.phase.terminal

    @action(text="Скопировать матрицу весов и установить нули на диагонали")
    def initialize(self, ctx: ControllerContext, request: StartRequest) -> None:
        ctx.distances = initialize_distances(request.weights)
        ctx.predecessors = initialize_predecessors(request.weights)
        ctx.size = len(ctx.distances)
        ctx.via = 0
        ctx.source = 0
        ctx.target = 0
        ctx.checks_done = 0
        ctx.phase = FramePhase.INITIAL
        ctx.check = None
        ctx.negative_vertices = ()

    @action(text="Проверить путь i -> j через промежуточную вершину k")
    def relax_current_cell(self, ctx: ControllerContext) -> None:
        via, source, target = ctx.via, ctx.source, ctx.target
        previous = ctx.distances[source][target]
        left = ctx.distances[source][via]
        right = ctx.distances[via][target]
        candidate = left + right if left is not None and right is not None else None

        result = previous
        changed = False
        if candidate is not None and (previous is None or candidate < previous):
            result = candidate
            ctx.distances[source][target] = candidate
            ctx.predecessors[source][target] = ctx.predecessors[via][target]
            changed = True

        ctx.check = CellCheck(
            via=via,
            source=source,
            target=target,
            previous=previous,
            left=left,
            right=right,
            candidate=candidate,
            result=result,
            changed=changed,
        )
        ctx.checks_done += 1

        # Переход к следующей тройке в порядке k -> i -> j.
        ctx.target += 1
        if ctx.target == ctx.size:
            ctx.target = 0
            ctx.source += 1
            if ctx.source == ctx.size:
                ctx.source = 0
                ctx.via += 1

        if ctx.via == ctx.size:
            ctx.negative_vertices = tuple(
                vertex
                for vertex, row in enumerate(ctx.distances)
                if row[vertex] is not None and row[vertex] < 0
            )
            ctx.phase = (
                FramePhase.NEGATIVE_CYCLE
                if ctx.negative_vertices
                else FramePhase.FINISHED
            )
        else:
            ctx.phase = FramePhase.STEP

    @action(text="Очистить рабочие данные и подготовить новый запуск")
    def clear(self, ctx: ControllerContext) -> None:
        ctx.distances = []
        ctx.predecessors = []
        ctx.size = 0
        ctx.via = ctx.source = ctx.target = 0
        ctx.checks_done = 0
        ctx.phase = FramePhase.RESET
        ctx.check = None
        ctx.negative_vertices = ()

    @action(emit=send_frame)
    def publish(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            FloydFrame(
                distances=tuple(tuple(row) for row in ctx.distances),
                predecessors=tuple(tuple(row) for row in ctx.predecessors),
                phase=ctx.phase,
                checks_done=ctx.checks_done,
                total_checks=ctx.size**3,
                check=ctx.check,
                negative_vertices=ctx.negative_vertices,
            )
        )

    on_start = transition(
        source=ready,
        event=start,
        actions=(initialize, publish),
        target=displaying,
    )

    on_display_finished = transition(
        source=displaying,
        event=ret_comp,
        guard=is_terminal,
        target=completed,
    )
    on_display_pause = transition(
        source=displaying,
        event=ret_comp,
        otherwise=True,
        target=paused,
    )

    on_step = transition(
        source=paused,
        event=step,
        actions=(relax_current_cell, publish),
        target=displaying,
    )

    on_reset_paused = transition(
        source=paused,
        event=reset,
        actions=(clear, publish),
        target=ready,
    )
    on_reset_completed = transition(
        source=completed,
        event=reset,
        actions=(clear, publish),
        target=ready,
    )


__all__ = ["ControllerContext", "FloydController"]
