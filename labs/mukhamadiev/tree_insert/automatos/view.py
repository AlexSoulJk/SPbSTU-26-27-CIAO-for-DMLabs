"""View: управляет ручным/автоматическим продвижением и состоянием окна."""

from __future__ import annotations
from dataclasses import dataclass, field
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

from ..contracts import ControlsPresentation, StartRequest, TreeFrame


@dataclass(slots=True)
class ViewContext(AutomatonContext):
    automatic: bool = False
    latest: TreeFrame | None = None
    history: list[TreeFrame] = field(default_factory=list)


class TreeView(ViewAutomaton[ViewContext]):
    """Принимает действия пользователя и публикует кадры дерева в окно."""

    idle = State(initial=True)
    running = State()
    paused = State()
    completed = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartRequest) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def frame_received(self, frame: TreeFrame) -> None: ...

    @required_command
    def start_controller(self, request: StartRequest) -> None: ...

    @required_command
    def next_controller_step(self) -> None: ...

    @required_command
    def reset_controller(self) -> None: ...

    @required_command(external=True)
    def display_frame(self, frame: TreeFrame) -> None: ...

    @required_command(external=True)
    def display_controls(self, controls: ControlsPresentation) -> None: ...

    @staticmethod
    def _busy_controls() -> ControlsPresentation:
        return ControlsPresentation(
            start_enabled=False,
            step_enabled=False,
            reset_enabled=False,
            inputs_enabled=False,
        )

    @staticmethod
    def _paused_controls() -> ControlsPresentation:
        return ControlsPresentation(
            start_enabled=False,
            step_enabled=True,
            reset_enabled=True,
            inputs_enabled=False,
        )

    @staticmethod
    def _ready_controls() -> ControlsPresentation:
        return ControlsPresentation(
            start_enabled=True,
            step_enabled=False,
            reset_enabled=False,
            inputs_enabled=True,
        )

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        # После завершения требуется явный сброс перед следующим запуском.
        return ControlsPresentation(
            start_enabled=False,
            step_enabled=False,
            reset_enabled=True,
            inputs_enabled=True,
        )

    @guard(text="автоматический режим и алгоритм ещё не завершён")
    def should_continue(self, ctx: ViewContext, frame: TreeFrame) -> bool:
        return ctx.automatic and not frame.done

    @guard(text="ручной режим и алгоритм ещё не завершён")
    def should_pause(self, ctx: ViewContext, frame: TreeFrame) -> bool:
        return not ctx.automatic and not frame.done

    @guard(text="кадр отмечен как завершающий")
    def is_completed(self, ctx: ViewContext, frame: TreeFrame) -> bool:
        return frame.done

    @action(emits=(start_controller, display_controls))
    def begin(
        self,
        ctx: ViewContext,
        request: StartRequest,
        emits: Emits,
    ) -> None:
        ctx.automatic = request.automatic
        ctx.latest = None
        ctx.history.clear()
        emits[self.start_controller](request)
        emits[self.display_controls](self._busy_controls())

    @action(emits=(next_controller_step, display_controls))
    def request_next(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.next_controller_step]()
        emits[self.display_controls](self._busy_controls())

    @action(emits=(display_frame, next_controller_step))
    def show_and_continue(
        self,
        ctx: ViewContext,
        frame: TreeFrame,
        emits: Emits,
    ) -> None:
        ctx.latest = frame
        ctx.history.append(frame)
        emits[self.display_frame](frame)
        emits[self.next_controller_step]()

    @action(emits=(display_frame, display_controls))
    def show_and_pause(
        self,
        ctx: ViewContext,
        frame: TreeFrame,
        emits: Emits,
    ) -> None:
        ctx.latest = frame
        ctx.history.append(frame)
        emits[self.display_frame](frame)
        emits[self.display_controls](self._paused_controls())

    @action(emits=(display_frame, display_controls))
    def show_completed(
        self,
        ctx: ViewContext,
        frame: TreeFrame,
        emits: Emits,
    ) -> None:
        ctx.latest = frame
        ctx.history.append(frame)
        emits[self.display_frame](frame)
        emits[self.display_controls](self._completed_controls())

    @action(emits=(reset_controller, display_controls))
    def reset_session(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.automatic = False
        ctx.latest = None
        ctx.history.clear()
        emits[self.reset_controller]()
        emits[self.display_controls](self._ready_controls())

    @action(emit=display_frame)
    def show_reset_frame(
        self,
        ctx: ViewContext,
        frame: TreeFrame,
        emit: Emit,
    ) -> None:
        ctx.latest = frame
        ctx.history.clear()
        ctx.history.append(frame)
        emit(frame)

    # Запуск и обработка кадров.
    on_idle_start = transition(
        source=idle,
        event=start_clicked,
        actions=(begin,),
        target=running,
    )
    on_frame_auto = transition(
        source=running,
        event=frame_received,
        guard=should_continue,
        actions=(show_and_continue,),
        target=running,
    )
    on_frame_manual = transition(
        source=running,
        event=frame_received,
        guard=should_pause,
        actions=(show_and_pause,),
        target=paused,
    )
    on_frame_done = transition(
        source=running,
        event=frame_received,
        guard=is_completed,
        actions=(show_completed,),
        target=completed,
    )
    on_frame_fallback = transition(
        source=running,
        event=frame_received,
        otherwise=True,
        actions=(show_completed,),
        target=completed,
    )

    # Ручной шаг.
    on_paused_step = transition(
        source=paused,
        event=step_clicked,
        actions=(request_next,),
        target=running,
    )

    # Сброс из паузы или после завершения. Дополнительный переход из running
    # защищает от события сброса, попавшего в очередь сразу после нажатия "Шаг".
    on_paused_reset = transition(
        source=paused,
        event=reset_clicked,
        actions=(reset_session,),
        target=idle,
    )
    on_completed_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(reset_session,),
        target=idle,
    )
    on_running_reset = transition(
        source=running,
        event=reset_clicked,
        actions=(reset_session,),
        target=idle,
    )

    # Сбросный кадр приходит от Controller уже после перехода View в idle.
    on_idle_reset_frame = transition(
        source=idle,
        event=frame_received,
        actions=(show_reset_frame,),
        target=idle,
    )

    # Защитные переходы для событий, которые могли попасть в очередь до блокировки.
    on_running_step_ignored = transition(source=running, event=step_clicked, target=running)
    on_running_start_ignored = transition(source=running, event=start_clicked, target=running)
    on_paused_start_ignored = transition(source=paused, event=start_clicked, target=paused)
    on_idle_step_ignored = transition(source=idle, event=step_clicked, target=idle)
    on_completed_step_ignored = transition(source=completed, event=step_clicked, target=completed)
    on_completed_start_ignored = transition(
        source=completed,
        event=start_clicked,
        target=completed,
    )
    on_idle_reset_ignored = transition(source=idle, event=reset_clicked, target=idle)


__all__ = ["TreeView", "ViewContext"]
