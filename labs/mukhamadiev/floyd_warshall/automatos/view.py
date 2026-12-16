"""View: координирует пошаговый/автоматический режим и обновление окна."""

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
    CalculationMode,
    ControlsPresentation,
    FloydFrame,
    FramePhase,
    StartRequest,
)


@dataclass(slots=True)
class ViewContext(AutomatonContext):
    """Текущий кадр и режим, выбранный перед запуском."""

    automatic: bool = False
    latest_frame: FloydFrame | None = None


class FloydView(ViewAutomaton[ViewContext]):
    """Принимает действия окна, показывает кадры и подтверждает их Controller."""

    idle = State(initial=True)
    receiving = State()
    painting = State()
    paused = State()
    completed = State()
    resetting = State()
    painting_reset = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartRequest) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def frame_received(self, frame: FloydFrame) -> None: ...

    @provided_command
    def paint_tick(self) -> None: ...

    @required_command
    def schedule_paint(self) -> None: ...

    @required_command
    def start_controller(self, request: StartRequest) -> None: ...

    @required_command
    def step_controller(self) -> None: ...

    @required_command
    def reset_controller(self) -> None: ...

    @required_command
    def acknowledge(self) -> None: ...

    @required_command(external=True)
    def render_frame(self, frame: FloydFrame) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @staticmethod
    def _initial_controls() -> ControlsPresentation:
        return ControlsPresentation(True, False, False, True, True)

    @staticmethod
    def _busy_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, False)

    @staticmethod
    def _paused_controls() -> ControlsPresentation:
        return ControlsPresentation(False, True, True, False, False)

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        # После завершения поля можно редактировать, но перед новым запуском нужен сброс.
        return ControlsPresentation(False, False, True, True, True)

    @guard(text="автоматический режим, кадр не является завершающим")
    def should_continue_automatically(self, ctx: ViewContext) -> bool:
        return (
            ctx.automatic
            and ctx.latest_frame is not None
            and not ctx.latest_frame.phase.terminal
            and ctx.latest_frame.phase is not FramePhase.RESET
        )

    @guard(text="ручной режим, кадр не является завершающим")
    def should_pause(self, ctx: ViewContext) -> bool:
        return (
            not ctx.automatic
            and ctx.latest_frame is not None
            and not ctx.latest_frame.phase.terminal
            and ctx.latest_frame.phase is not FramePhase.RESET
        )

    @guard(text="алгоритм завершён или обнаружен отрицательный цикл")
    def is_completed(self, ctx: ViewContext) -> bool:
        return ctx.latest_frame is not None and ctx.latest_frame.phase.terminal

    @action(emits=(render_controls, start_controller))
    def begin(self, ctx: ViewContext, request: StartRequest, emits: Emits) -> None:
        ctx.automatic = request.mode is CalculationMode.AUTOMATIC
        ctx.latest_frame = None
        emits[self.render_controls](self._busy_controls())
        emits[self.start_controller](request)

    @action(emit=schedule_paint)
    def store_frame(self, ctx: ViewContext, frame: FloydFrame, emit: Emit) -> None:
        ctx.latest_frame = frame
        emit()

    @action(emits=(render_frame, render_controls, acknowledge, step_controller))
    def show_and_continue(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.latest_frame is not None
        emits[self.render_frame](ctx.latest_frame)
        # Подтверждение ставится в очередь до следующего шага Controller.
        emits[self.acknowledge]()
        emits[self.render_controls](self._busy_controls())
        emits[self.step_controller]()

    @action(emits=(render_frame, render_controls, acknowledge))
    def show_and_pause(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.latest_frame is not None
        emits[self.render_frame](ctx.latest_frame)
        emits[self.acknowledge]()
        emits[self.render_controls](self._paused_controls())

    @action(emits=(render_frame, render_controls, acknowledge))
    def show_completed(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.latest_frame is not None
        emits[self.render_frame](ctx.latest_frame)
        emits[self.acknowledge]()
        emits[self.render_controls](self._completed_controls())

    @action(emits=(render_controls, step_controller))
    def request_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._busy_controls())
        emits[self.step_controller]()

    @action(emits=(reset_controller, render_controls))
    def request_reset(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.automatic = False
        emits[self.render_controls](self._busy_controls())
        emits[self.reset_controller]()

    @action(emits=(render_frame, render_controls))
    def show_reset(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.latest_frame is not None
        emits[self.render_frame](ctx.latest_frame)
        emits[self.render_controls](self._initial_controls())

    # Запуск и получение первого/последующих кадров.
    on_start = transition(
        source=idle,
        event=start_clicked,
        actions=(begin,),
        target=receiving,
    )
    on_receive_frame = transition(
        source=receiving,
        event=frame_received,
        actions=(store_frame,),
        target=painting,
    )

    # После отображения кадра View подтверждает его Controller.
    on_paint_auto = transition(
        source=painting,
        event=paint_tick,
        guard=should_continue_automatically,
        actions=(show_and_continue,),
        target=receiving,
    )
    on_paint_manual = transition(
        source=painting,
        event=paint_tick,
        guard=should_pause,
        actions=(show_and_pause,),
        target=paused,
    )
    on_paint_completed = transition(
        source=painting,
        event=paint_tick,
        otherwise=True,
        actions=(show_completed,),
        target=completed,
    )

    # Ручной шаг.
    on_next = transition(
        source=paused,
        event=step_clicked,
        actions=(request_next,),
        target=receiving,
    )

    # Сброс из паузы/завершения. Controller отправит специальный RESET-кадр.
    on_reset_paused = transition(
        source=paused,
        event=reset_clicked,
        actions=(request_reset,),
        target=resetting,
    )
    on_reset_completed = transition(
        source=completed,
        event=reset_clicked,
        actions=(request_reset,),
        target=resetting,
    )
    on_receive_reset = transition(
        source=resetting,
        event=frame_received,
        actions=(store_frame,),
        target=painting_reset,
    )
    on_paint_reset = transition(
        source=painting_reset,
        event=paint_tick,
        actions=(show_reset,),
        target=idle,
    )

    # Защитные переходы для событий, уже попавших в очередь до блокировки кнопок.
    on_idle_step_ignored = transition(source=idle, event=step_clicked, target=idle)
    on_idle_reset_ignored = transition(source=idle, event=reset_clicked, target=idle)
    on_idle_stale_frame_ignored = transition(source=idle, event=frame_received, target=idle)

    on_receiving_start_ignored = transition(source=receiving, event=start_clicked, target=receiving)
    on_receiving_step_ignored = transition(source=receiving, event=step_clicked, target=receiving)
    on_receiving_reset_ignored = transition(source=receiving, event=reset_clicked, target=receiving)

    on_painting_start_ignored = transition(source=painting, event=start_clicked, target=painting)
    on_painting_step_ignored = transition(source=painting, event=step_clicked, target=painting)
    on_painting_reset_ignored = transition(source=painting, event=reset_clicked, target=painting)

    on_paused_start_ignored = transition(source=paused, event=start_clicked, target=paused)
    on_completed_start_ignored = transition(source=completed, event=start_clicked, target=completed)
    on_completed_step_ignored = transition(source=completed, event=step_clicked, target=completed)

    on_resetting_start_ignored = transition(source=resetting, event=start_clicked, target=resetting)
    on_resetting_step_ignored = transition(source=resetting, event=step_clicked, target=resetting)
    on_resetting_reset_ignored = transition(source=resetting, event=reset_clicked, target=resetting)

    on_paint_reset_start_ignored = transition(
        source=painting_reset, event=start_clicked, target=painting_reset
    )
    on_paint_reset_step_ignored = transition(
        source=painting_reset, event=step_clicked, target=painting_reset
    )
    on_paint_reset_reset_ignored = transition(
        source=painting_reset, event=reset_clicked, target=painting_reset
    )


__all__ = ["FloydView", "ViewContext"]
