"""View автомат BubbleSort."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ciao import (
    Automaton,
    AutomatonContext,
    Emits,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    ArraySnapshot,
    ControlsPresentation,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: Optional[ArraySnapshot] = None


class View(Automaton[ViewContext]):
    idle = State(initial=True)
    step_pending = State()
    step_ready = State()
    auto_running = State()
    completed = State()
    reset_pending = State()

    @provided_command(external=True)
    def start_step_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def start_auto_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: ArraySnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def start_auto(self, request: StartInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_data(self, snapshot: ArraySnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard
    def phase_is_running(self, ctx: ViewContext, snapshot: ArraySnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.RUNNING

    @guard
    def phase_is_completed(self, ctx: ViewContext, snapshot: ArraySnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @guard
    def phase_is_idle(self, ctx: ViewContext, snapshot: ArraySnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.IDLE

    @action
    def apply_snapshot(self, ctx: ViewContext, snapshot: ArraySnapshot) -> None:
        ctx.snapshot = snapshot

    @staticmethod
    def _busy_controls() -> ControlsPresentation:
        return ControlsPresentation(
            inputs_enabled=False,
            start_step_enabled=False,
            start_auto_enabled=False,
            step_enabled=False,
            reset_enabled=False,
        )

    @staticmethod
    def _idle_controls() -> ControlsPresentation:
        return ControlsPresentation(
            inputs_enabled=True,
            start_step_enabled=True,
            start_auto_enabled=True,
            step_enabled=False,
            reset_enabled=False,
        )

    @staticmethod
    def _step_ready_controls() -> ControlsPresentation:
        return ControlsPresentation(
            inputs_enabled=False,
            start_step_enabled=False,
            start_auto_enabled=False,
            step_enabled=True,
            reset_enabled=True,
        )

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        return ControlsPresentation(
            inputs_enabled=True,
            start_step_enabled=True,
            start_auto_enabled=True,
            step_enabled=False,
            reset_enabled=True,
        )

    @action(emits=(start, render_controls, render_status))
    def publish_start_step(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.start](request)
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Запуск (пошагово)...", "green"))

    @action(emits=(start_auto, render_controls, render_status))
    def publish_start_auto(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.start_auto](request)
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Автоматическая сортировка...", "green"))

    @action(emits=(tick, render_controls, render_status))
    def publish_step(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Выполняется сравнение...", "green"))

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Сброс...", "blue"))

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def render_step_ready(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        snap = ctx.snapshot
        emits[self.render_data](snap)
        emits[self.render_controls](self._step_ready_controls())
        emits[self.render_status](StatusPresentation(f"i={snap.i}, j={snap.j}, ticks={snap.ticks}", "green"))
        emits[self.ret_comp]()

    @action(emits=(render_data, ret_comp))
    def render_auto_step(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_data](ctx.snapshot)
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def render_completed(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        snap = ctx.snapshot
        emits[self.render_data](snap)
        emits[self.render_controls](self._completed_controls())
        emits[self.render_status](StatusPresentation(f"Сортировка завершена (ticks: {snap.ticks})", "blue"))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def render_idle(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_data](ctx.snapshot)
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](StatusPresentation("Сброшено. Введите массив и нажмите «Старт».", "blue"))
        emits[self.ret_comp]()

    on_start_step = transition(source=idle, event=start_step_clicked, actions=(publish_start_step,), target=step_pending)
    on_start_auto = transition(source=idle, event=start_auto_clicked, actions=(publish_start_auto,), target=auto_running)
    on_step_click = transition(source=step_ready, event=step_clicked, actions=(publish_step,), target=step_pending)
    on_step_reset = transition(source=step_ready, event=reset_clicked, actions=(publish_reset,), target=reset_pending)
    on_completed_start_step = transition(source=completed, event=start_step_clicked, actions=(publish_start_step,), target=step_pending)
    on_completed_start_auto = transition(source=completed, event=start_auto_clicked, actions=(publish_start_auto,), target=auto_running)
    on_completed_reset = transition(source=completed, event=reset_clicked, actions=(publish_reset,), target=reset_pending)
    on_step_draw_running = transition(source=step_pending, event=draw, guard=phase_is_running, actions=(apply_snapshot, render_step_ready), target=step_ready)
    on_step_draw_completed = transition(source=step_pending, event=draw, guard=phase_is_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_step_draw_idle = transition(source=step_pending, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)
    on_auto_draw_running = transition(source=auto_running, event=draw, guard=phase_is_running, actions=(apply_snapshot, render_auto_step), target=auto_running)
    on_auto_draw_completed = transition(source=auto_running, event=draw, guard=phase_is_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_auto_draw_idle = transition(source=auto_running, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)
    on_reset_draw_running = transition(source=reset_pending, event=draw, guard=phase_is_running, actions=(apply_snapshot, render_step_ready), target=step_ready)
    on_reset_draw_completed = transition(source=reset_pending, event=draw, guard=phase_is_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_reset_draw_idle = transition(source=reset_pending, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)


__all__ = ["View", "ViewContext"]