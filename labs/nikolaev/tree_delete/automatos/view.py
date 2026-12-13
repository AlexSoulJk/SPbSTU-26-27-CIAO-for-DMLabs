
from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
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
    DataPresentation,
    StartInput,
    StatusPresentation,
    TreeSnapshot,
)


@dataclass
class ViewContext(AutomatonContext):
    history: list[TreeSnapshot] = field(default_factory=list)
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


class TreeDeleteView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    running = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def run_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TreeSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="операция завершена")
    def is_finished(
        self,
        ctx: ViewContext,
        snapshot: TreeSnapshot,
    ) -> bool:
        return snapshot.finished

    @guard(text="режим выполнения до конца")
    def run_mode(
        self,
        ctx: ViewContext,
        snapshot: TreeSnapshot,
    ) -> bool:
        return (
            ctx.mode is CalculationMode.RUN_TO_COMPLETION
            and not snapshot.finished
        )

    @action(text="сохранить параметры запуска")
    def remember_start(
        self,
        ctx: ViewContext,
        request: StartInput,
    ) -> None:
        ctx.history = [
            TreeSnapshot(
                nodes=(),
                root=None,
                current=None,
                phase="start",
                message="Построение исходного дерева",
                finished=False,
            )
        ]
        ctx.mode = request.mode

    @action(text="добавить снимок")
    def record_snapshot(
        self,
        ctx: ViewContext,
        snapshot: TreeSnapshot,
    ) -> None:
        ctx.history.append(snapshot)

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(ctx.history[-1])

    @staticmethod
    def _status(ctx: ViewContext) -> StatusPresentation:
        snapshot = ctx.history[-1]
        return StatusPresentation(
            f"Шаг {len(ctx.history)}: {snapshot.message}"
        )

    @staticmethod
    def _busy_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False)

    @staticmethod
    def _ready_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(False, True, False, True)

    @staticmethod
    def _completed_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(True, False, True, False)

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(reset, start, render_data, render_controls, render_status))
    def publish_restart(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.reset]()
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(ret_comp, render_controls))
    def publish_continue(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.ret_comp]()
        emits[self.render_controls](self._busy_controls(ctx))

    @action(emits=(ret_comp, render_controls))
    def publish_run(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.mode = CalculationMode.RUN_TO_COMPLETION
        emits[self.ret_comp]()
        emits[self.render_controls](self._busy_controls(ctx))

    @action(emits=(ret_comp,))
    def publish_resume(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_ready(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._ready_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(render_data, render_controls, render_status))
    def publish_completed(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._completed_controls(ctx))
        emits[self.render_status](self._status(ctx))

    on_idle_start = transition(
        source=idle,
        event=init_clicked,
        actions=(remember_start, publish_start),
        target=running,
    )

    on_draw_finished = transition(
        source=running,
        event=draw,
        guard=is_finished,
        actions=(record_snapshot, publish_completed),
        target=completed,
    )

    on_draw_run = transition(
        source=running,
        event=draw,
        guard=run_mode,
        actions=(record_snapshot, publish_resume),
        target=running,
    )

    on_draw_ready = transition(
        source=running,
        event=draw,
        otherwise=True,
        actions=(record_snapshot, publish_ready),
        target=ready,
    )

    on_ready_next = transition(
        source=ready,
        event=next_clicked,
        actions=(publish_continue,),
        target=running,
    )

    on_ready_run = transition(
        source=ready,
        event=run_clicked,
        actions=(publish_run,),
        target=running,
    )

    on_ready_restart = transition(
        source=ready,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )

    on_completed_restart = transition(
        source=completed,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )

    on_running_next = transition(
        source=running,
        event=next_clicked,
        target=running,
    )

    on_running_restart = transition(
        source=running,
        event=init_clicked,
        target=running,
    )

    on_completed_next = transition(
        source=completed,
        event=next_clicked,
        target=completed,
    )


__all__ = ["TreeDeleteView", "ViewContext"]
