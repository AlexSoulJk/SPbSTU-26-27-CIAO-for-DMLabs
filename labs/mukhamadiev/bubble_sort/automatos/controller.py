"""Controller: хранит данные и выполняет сортировку пузырьком."""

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
from ..contracts import ExecutionPhase, RunMode, SortSnapshot, StartRequest


@dataclass
class BubbleContext(AutomatonContext):
    """Рабочие переменные алгоритма. Отдельны для каждого AutomatonObject."""

    values: list[int] = field(default_factory=list)
    mode: RunMode = RunMode.STEP_BY_STEP
    pass_index: int = 0
    next_index: int = 0
    compared_pair: tuple[int, int] | None = None
    left_before: int | None = None
    right_before: int | None = None
    swapped: bool | None = None
    comparisons: int = 0
    swaps: int = 0
    phase: ExecutionPhase = ExecutionPhase.IDLE


class BubbleController(ControllerAutomaton[BubbleContext]):
    """Выполняет ровно одно сравнение соседей за каждую команду tick."""

    idle = State(initial=True)
    ready = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartRequest) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def frame_acknowledged(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def publish_frame(self, snapshot: SortSnapshot) -> None: ...

    @required_command
    def automatic_tick(self) -> None: ...

    @guard(text="в массиве меньше двух элементов")
    def no_comparisons_needed(
        self, ctx: BubbleContext, request: StartRequest
    ) -> bool:
        return len(request.values) < 2

    @guard(text="показанный кадр завершает сортировку")
    def frame_is_final(self, ctx: BubbleContext) -> bool:
        return ctx.phase is ExecutionPhase.COMPLETED

    @guard(text="выбран автоматический режим")
    def automatic_mode_is_active(self, ctx: BubbleContext) -> bool:
        return ctx.phase is ExecutionPhase.RUNNING and ctx.mode is RunMode.AUTOMATIC

    @guard(text="обрабатывается последнее сравнение последнего прохода")
    def is_last_comparison(self, ctx: BubbleContext) -> bool:
        return (
            len(ctx.values) >= 2
            and ctx.pass_index == len(ctx.values) - 2
            and ctx.next_index == 0
        )

    @action(text="копирует входной массив и обнуляет счётчики")
    def load_request(self, ctx: BubbleContext, request: StartRequest) -> None:
        ctx.values = list(request.values)
        ctx.mode = request.mode
        ctx.pass_index = 0
        ctx.next_index = 0
        ctx.compared_pair = None
        ctx.left_before = None
        ctx.right_before = None
        ctx.swapped = None
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.phase = (
            ExecutionPhase.COMPLETED
            if len(ctx.values) < 2
            else ExecutionPhase.RUNNING
        )

    @action(text="сравнивает A[i] и A[i + 1]")
    def compare_neighbours(self, ctx: BubbleContext) -> None:
        index = ctx.next_index
        left = ctx.values[index]
        right = ctx.values[index + 1]

        ctx.compared_pair = (index, index + 1)
        ctx.left_before = left
        ctx.right_before = right
        ctx.swapped = left > right
        ctx.comparisons += 1

        if ctx.swapped:
            ctx.values[index], ctx.values[index + 1] = right, left
            ctx.swaps += 1

        ctx.next_index += 1
        pass_length = len(ctx.values) - ctx.pass_index - 1
        if ctx.next_index >= pass_length:
            ctx.pass_index += 1
            ctx.next_index = 0

    @action(text="отмечает завершение сортировки")
    def mark_completed(self, ctx: BubbleContext) -> None:
        ctx.phase = ExecutionPhase.COMPLETED

    @action(text="очищает рабочие данные")
    def clear_model(self, ctx: BubbleContext) -> None:
        ctx.values.clear()
        ctx.pass_index = 0
        ctx.next_index = 0
        ctx.compared_pair = None
        ctx.left_before = None
        ctx.right_before = None
        ctx.swapped = None
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.phase = ExecutionPhase.IDLE

    @action(emit=publish_frame)
    def send_frame(self, ctx: BubbleContext, emit: Emit) -> None:
        suffix = len(ctx.values) if ctx.phase is ExecutionPhase.COMPLETED else ctx.pass_index
        emit(
            SortSnapshot(
                values=tuple(ctx.values),
                pass_index=ctx.pass_index,
                next_index=ctx.next_index,
                compared_pair=ctx.compared_pair,
                left_before=ctx.left_before,
                right_before=ctx.right_before,
                swapped=ctx.swapped,
                sorted_suffix=suffix,
                comparisons=ctx.comparisons,
                swaps=ctx.swaps,
                phase=ctx.phase,
            )
        )

    @action(emit=automatic_tick)
    def schedule_automatic_tick(self, ctx: BubbleContext, emit: Emit) -> None:
        emit()


    on_start_trivial = transition(
        source=idle,
        event=start,
        guard=no_comparisons_needed,
        actions=(load_request, send_frame),
        target=publishing,
    )
    on_start_regular = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(load_request, send_frame),
        target=publishing,
    )
    # Сначала выполняется сравнение, затем View получает неизменяемый снимок.
    on_last_comparison = transition(
        source=ready,
        event=tick,
        guard=is_last_comparison,
        actions=(compare_neighbours, mark_completed, send_frame),
        target=publishing,
    )
    on_regular_comparison = transition(
        source=ready,
        event=tick,
        otherwise=True,
        actions=(compare_neighbours, send_frame),
        target=publishing,
    )

    # Controller не начинает следующий шаг пока View не подтвердит показ кадра.
    on_acknowledged_final_frame = transition(
        source=publishing,
        event=frame_acknowledged,
        guard=frame_is_final,
        target=completed,
    )
    on_acknowledged_automatic_frame = transition(
        source=publishing,
        event=frame_acknowledged,
        guard=automatic_mode_is_active,
        actions=(schedule_automatic_tick,),
        target=ready,
    )
    on_acknowledged_manual_frame = transition(
        source=publishing,
        event=frame_acknowledged,
        otherwise=True,
        target=ready,
    )

    on_reset = transition(
        source=completed,
        event=reset,
        actions=(clear_model, send_frame),
        target=idle,
    )


__all__ = ["BubbleContext", "BubbleController"]
