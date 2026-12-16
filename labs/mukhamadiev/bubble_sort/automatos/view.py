"""View: принимает кадры Controller и готовит данные для Window."""

from __future__ import annotations
from dataclasses import dataclass
from ciao import (
    AutomatonContext,
    Emit,
    Emits,
    State,
    ViewAutomaton,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    BoardPresentation,
    ControlPresentation,
    ExecutionPhase,
    RunMode,
    SortSnapshot,
    StartRequest,
    StatusPresentation,
)


@dataclass
class BubbleViewContext(AutomatonContext):
    """Последний снимок и режим, выбранный перед запуском."""

    mode: RunMode = RunMode.STEP_BY_STEP
    snapshot: SortSnapshot | None = None


class BubbleView(ViewAutomaton[BubbleViewContext]):
    """Координирует команды пользователя и публикацию кадров на экран."""

    idle = State(initial=True)
    waiting_for_frame = State()
    manual_ready = State()
    automatic_running = State()
    completed = State()
    resetting = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartRequest) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: SortSnapshot) -> None: ...

    @required_command
    def start(self, request: StartRequest) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def acknowledge(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def render_board(self, presentation: BoardPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="Controller сообщил о завершении")
    def received_completed_snapshot(
        self, ctx: BubbleViewContext, snapshot: SortSnapshot
    ) -> bool:
        return snapshot.phase is ExecutionPhase.COMPLETED

    @guard(text="кадр относится к автоматическому режиму")
    def received_automatic_snapshot(
        self, ctx: BubbleViewContext, snapshot: SortSnapshot
    ) -> bool:
        return (
            snapshot.phase is ExecutionPhase.RUNNING
            and ctx.mode is RunMode.AUTOMATIC
        )

    @guard(text="Controller вернул пустое состояние после сброса")
    def received_idle_snapshot(
        self, ctx: BubbleViewContext, snapshot: SortSnapshot
    ) -> bool:
        return snapshot.phase is ExecutionPhase.IDLE

    @action(text="запоминает выбранный режим")
    def remember_request(
        self, ctx: BubbleViewContext, request: StartRequest
    ) -> None:
        ctx.mode = request.mode

    @action(text="сохраняет последний снимок Controller")
    def remember_snapshot(
        self, ctx: BubbleViewContext, snapshot: SortSnapshot
    ) -> None:
        ctx.snapshot = snapshot

    @staticmethod
    def _board(snapshot: SortSnapshot) -> BoardPresentation:
        return BoardPresentation(
            values=snapshot.values,
            active_pair=snapshot.compared_pair,
            sorted_suffix=snapshot.sorted_suffix,
            pass_number=snapshot.pass_index + 1,
            comparisons=snapshot.comparisons,
            swaps=snapshot.swaps,
            left_before=snapshot.left_before,
            right_before=snapshot.right_before,
            swapped=snapshot.swapped,
            completed=snapshot.phase is ExecutionPhase.COMPLETED,
        )

    @action(emits=(start, render_controls, render_status))
    def launch_controller(
        self,
        ctx: BubbleViewContext,
        request: StartRequest,
        emits: Emits,
    ) -> None:
        emits[self.start](request)
        emits[self.render_controls](
            ControlPresentation(False, False, False, False, False, False)
        )
        emits[self.render_status](
            StatusPresentation("Запуск", "Подготавливаю массив к сортировке…")
        )

    @action(emits=(tick, render_controls, render_status))
    def request_manual_step(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](
            ControlPresentation(False, True, False, False, False, False)
        )
        emits[self.render_status](
            StatusPresentation("Вычисление", "Выполняется одно сравнение соседних элементов…")
        )

    @action(emits=(render_board, render_controls, render_status, acknowledge))
    def show_manual_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        frame = ctx.snapshot
        emits[self.render_board](self._board(frame))
        emits[self.render_controls](
            ControlPresentation(False, True, True, False, False, False)
        )
        if frame.compared_pair is None:
            message = "Начальное состояние. Нажмите \"Следующее сравнение\"."
        elif frame.swapped:
            left, right = frame.compared_pair
            message = (
                f"A[{left}] = {frame.left_before} > A[{right}] = "
                f"{frame.right_before}: элементы переставлены."
            )
        else:
            left, right = frame.compared_pair
            message = (
                f"A[{left}] = {frame.left_before} <= A[{right}] = "
                f"{frame.right_before}: обмен не нужен."
            )
        emits[self.render_status](
            StatusPresentation(
                f"Проход {max(frame.pass_index + 1, 1)}",
                f"Сравнений: {frame.comparisons}. Обменов: {frame.swaps}. {message}",
            )
        )
        emits[self.acknowledge]()

    @action(emits=(render_board, render_controls, render_status, acknowledge))
    def show_automatic_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        frame = ctx.snapshot
        emits[self.render_board](self._board(frame))
        emits[self.render_controls](
            ControlPresentation(False, False, False, False, False, False)
        )
        if frame.compared_pair is None:
            message = "Автоматический режим запущен. Первое сравнение будет выполнено следующим шагом."
        elif frame.swapped:
            message = "Соседние элементы переставлены. Автоматический режим продолжится."
        else:
            message = "Соседние элементы уже упорядочены. Автоматический режим продолжится."
        emits[self.render_status](
            StatusPresentation(
                f"Автоматический проход {max(frame.pass_index + 1, 1)}",
                f"Сравнений: {frame.comparisons}. Обменов: {frame.swaps}. {message}",
            )
        )
        emits[self.acknowledge]()

    @action(emits=(render_board, render_controls, render_status, acknowledge))
    def show_completed_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        frame = ctx.snapshot
        emits[self.render_board](self._board(frame))
        emits[self.render_controls](
            ControlPresentation(False, False, False, True, True, True)
        )
        if len(frame.values) < 2:
            detail = "В массиве меньше двух элементов, поэтому он уже отсортирован."
        else:
            detail = (
                f"Итог: {list(frame.values)}. Выполнено сравнений: {frame.comparisons}, "
                f"обменов: {frame.swaps}. Для нового запуска нажмите \"Сброс\"."
            )
        emits[self.render_status](StatusPresentation("Сортировка завершена", detail))
        emits[self.acknowledge]()

    @action(emits=(reset, render_controls, render_status))
    def request_reset(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](
            ControlPresentation(False, False, False, False, False, False)
        )
        emits[self.render_status](StatusPresentation("Сброс", "Очищаю данные предыдущего запуска…"))

    @action(emit=render_status)
    def report_unexpected_reset_frame(
        self,
        ctx: BubbleViewContext,
        snapshot: SortSnapshot,
        emit: Emit,
    ) -> None:
        emit(
            StatusPresentation(
                "Ошибка сброса",
                f"Ожидался снимок IDLE, получен {snapshot.phase.value}. "
            )
        )

    @action(emits=(render_board, render_controls, render_status))
    def show_idle_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_board](self._board(ctx.snapshot))
        emits[self.render_controls](
            ControlPresentation(True, False, False, False, True, True)
        )
        emits[self.render_status](
            StatusPresentation("Готово к запуску", "Введите массив и выберите режим сортировки.")
        )

    on_start = transition(
        source=idle,
        event=start_clicked,
        actions=(remember_request, launch_controller),
        target=waiting_for_frame,
    )

    # Первый снимок и кадры после ручного шага обрабатываются одинаково.
    on_completed_frame = transition(
        source=waiting_for_frame,
        event=draw,
        guard=received_completed_snapshot,
        actions=(remember_snapshot, show_completed_frame),
        target=completed,
    )
    on_automatic_frame = transition(
        source=waiting_for_frame,
        event=draw,
        guard=received_automatic_snapshot,
        actions=(remember_snapshot, show_automatic_frame),
        target=automatic_running,
    )
    on_manual_frame = transition(
        source=waiting_for_frame,
        event=draw,
        otherwise=True,
        actions=(remember_snapshot, show_manual_frame),
        target=manual_ready,
    )

    on_next = transition(
        source=manual_ready,
        event=next_clicked,
        actions=(request_manual_step,),
        target=waiting_for_frame,
    )

    on_auto_completed = transition(
        source=automatic_running,
        event=draw,
        guard=received_completed_snapshot,
        actions=(remember_snapshot, show_completed_frame),
        target=completed,
    )
    on_auto_progress = transition(
        source=automatic_running,
        event=draw,
        otherwise=True,
        actions=(remember_snapshot, show_automatic_frame),
        target=automatic_running,
    )

    on_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(request_reset,),
        target=resetting,
    )
    on_reset_frame = transition(
        source=resetting,
        event=draw,
        guard=received_idle_snapshot,
        actions=(remember_snapshot, show_idle_frame),
        target=idle,
    )

    on_unexpected_reset_frame = transition(
        source=resetting,
        event=draw,
        otherwise=True,
        actions=(report_unexpected_reset_frame,),
        target=resetting,
    )


__all__ = ["BubbleView", "BubbleViewContext"]
