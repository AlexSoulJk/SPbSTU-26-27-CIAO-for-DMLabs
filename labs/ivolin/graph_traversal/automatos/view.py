"""View-автомат: два CIAO tick на одну извлечённую вершину."""
from __future__ import annotations

from dataclasses import dataclass
from ciao import (
    AutomatonContext, Emit, Emits, State, ViewAutomaton, action,
    provided_command, required_command, transition,
)
from ..contracts import StartInput, TraversalPresentation, TraversalSnapshot


@dataclass
class TraversalViewContext(AutomatonContext):
    """Хранит текущий кадр и число событий View.tick."""
    snapshot: TraversalSnapshot | None = None
    view_ticks: int = 0


class TraversalView(ViewAutomaton[TraversalViewContext]):
    """Принимает команды интерфейса и отображает снимки модели."""
    idle = State(initial=True)
    active = State()
    draw_queue = State()
    draw_marks = State()
    awaiting_frame = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None:
        """Получает команду запуска от интерфейса Tkinter."""
        ...

    @provided_command(external=True)
    def next_clicked(self) -> None:
        """Получает команду следующего шага от интерфейса."""
        ...

    @provided_command(external=True)
    def frame_presented(self) -> None:
        """Подтверждает, что обычный кадр уже отображён."""
        ...

    @provided_command
    def draw(self, snapshot: TraversalSnapshot) -> None:
        """Принимает вычислительный снимок от Controller."""
        ...

    @provided_command
    def complete(self, snapshot: TraversalSnapshot) -> None:
        """Принимает финальный снимок от Controller."""
        ...

    @provided_command
    def tick(self) -> None:
        """Выполняет один этап автоматной визуализации."""
        ...

    @provided_command
    def restart_ready(self) -> None:
        """Принимает сигнал разрешения нового запуска."""
        ...

    @provided_command
    def step_ready(self) -> None:
        """Принимает сигнал готовности к следующему шагу."""
        ...

    @required_command
    def start(self, request: StartInput) -> None:
        """Отправляет запрос нового запуска Controller."""
        ...

    @required_command
    def next_step(self) -> None:
        """Отправляет запрос шага Controller."""
        ...

    @required_command
    def draw_completed(self) -> None:
        """Подтверждает Controller окончание отображения кадра."""
        ...

    @required_command
    def continue_render(self) -> None:
        """Запускает очередной этап визуализации."""
        ...

    @required_command(external=True)
    def render_data(self, presentation: TraversalPresentation) -> None:
        """Передаёт окну готовый промежуточный кадр."""
        ...

    @required_command(external=True)
    def render_final(self, presentation: TraversalPresentation) -> None:
        """Передаёт окну финальный кадр."""
        ...

    @required_command(external=True)
    def allow_restart(self) -> None:
        """Разрешает окну менять данные и запускать новый обход."""
        ...

    @required_command(external=True)
    def allow_step(self) -> None:
        """Активирует кнопку очередного шага."""
        ...

    @action(emit=start)
    def request_start(self, ctx: TraversalViewContext, request: StartInput, emit: Emit) -> None:
        """Передаёт параметры нового запуска Controller и сбрасывает счётчик кадров."""
        ctx.snapshot = None
        ctx.view_ticks = 0
        emit(request)

    @action(emit=next_step)
    def request_step(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Передаёт Controller запрос на очередной шаг."""
        emit()

    @action(emit=continue_render)
    def remember(self, ctx: TraversalViewContext, snapshot: TraversalSnapshot, emit: Emit) -> None:
        """Сохраняет снимок и начинает два перехода рисования View."""
        ctx.snapshot = snapshot
        emit()

    @action(emit=continue_render)
    def draw_queue_tick(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Учитывает переход рисования очереди или стека."""
        ctx.view_ticks += 1
        emit()

    @action(emit=render_data)
    def draw_marks_tick(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Учитывает переход рисования меток и выдаёт готовый кадр окну."""
        ctx.view_ticks += 1
        if ctx.snapshot is None:
            raise RuntimeError("View.tick без snapshot")
        emit(TraversalPresentation(ctx.snapshot, ctx.view_ticks))

    @action(emit=draw_completed)
    def acknowledge(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Возвращает Controller подтверждение отображения кадра."""
        emit()

    # Controller.complete is not a draw frame: it MUST NOT trigger frame_presented.
    @action(emit=render_final)
    def show_completed(self, ctx: TraversalViewContext, snapshot: TraversalSnapshot, emit: Emit) -> None:
        """Показывает финальный снимок без повторного подтверждения кадра."""
        ctx.snapshot = snapshot
        emit(TraversalPresentation(snapshot, ctx.view_ticks))

    @action(emit=allow_restart)
    def notify_restart(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Разрешает окну новый запуск после завершения Controller."""
        emit()

    @action(emit=allow_step)
    def notify_step(self, ctx: TraversalViewContext, emit: Emit) -> None:
        """Разрешает окну следующий шаг при состоянии paused."""
        emit()

    on_start = transition(source=idle, event=start_clicked, actions=(request_start,), target=active)
    on_restart = transition(source=active, event=start_clicked, actions=(request_start,), target=active)
    on_next = transition(source=active, event=next_clicked, actions=(request_step,), target=active)
    on_draw = transition(source=active, event=draw, actions=(remember,), target=draw_queue)
    on_queue_tick = transition(source=draw_queue, event=tick, actions=(draw_queue_tick,), target=draw_marks)
    on_marks_tick = transition(source=draw_marks, event=tick, actions=(draw_marks_tick,), target=awaiting_frame)
    on_ack = transition(source=awaiting_frame, event=frame_presented, actions=(acknowledge,), target=active)
    on_complete = transition(source=active, event=complete, actions=(show_completed,), target=active)
    on_restart_ready = transition(source=active, event=restart_ready, actions=(notify_restart,), target=active)
    on_step_ready = transition(source=active, event=step_ready, actions=(notify_step,), target=active)
