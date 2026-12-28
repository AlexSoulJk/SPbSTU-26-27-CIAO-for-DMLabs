"""View-автомат решета Эратосфена."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from ciao import (
    Automaton,
    AutomatonContext,
    Emit,
    Emits,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    ControlsPresentation,
    SieveSnapshot,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: Optional[SieveSnapshot] = None


class View(Automaton[ViewContext]):
    idle = State(initial=True)
    step_pending = State()
    step_ready = State()
    auto_running = State()
    completed = State()
    reset_pending = State()

    @provided_command(external=True)
    def start_step_clicked(self, input: StartInput) -> None: ...

    @provided_command(external=True)
    def start_auto_clicked(self, input: StartInput) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: SieveSnapshot) -> None: ...

    @required_command
    def start(self, input: StartInput) -> None: ...

    @required_command
    def start_auto(self, input: StartInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render_data(self, snapshot: SieveSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard
    def phase_running(self, ctx: ViewContext, snapshot: SieveSnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.RUNNING

    @guard
    def phase_completed(self, ctx: ViewContext, snapshot: SieveSnapshot) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def apply_snapshot(self, ctx: ViewContext, snapshot: SieveSnapshot) -> None:
        ctx.snapshot = snapshot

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
    def _busy_controls() -> ControlsPresentation:
        return ControlsPresentation(
            inputs_enabled=False,
            start_step_enabled=False,
            start_auto_enabled=False,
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

    @staticmethod
    def _step_status(snap: SieveSnapshot) -> StatusPresentation:
        if snap.current_x is None:
            return StatusPresentation(
                f"Поиск очередного простого... "
                f"тиков: {snap.ticks}, шагов: {snap.steps}",
                "blue",
            )
        return StatusPresentation(
            f"x = {snap.current_x}, y = {snap.current_y}, "
            f"осталось в B: {len(snap.remaining)}, "
            f"тиков: {snap.ticks}, шагов: {snap.steps}",
            "green",
        )

    @action(emits=(start, render_controls, render_status))
    def publish_start_step(self, ctx: ViewContext, input: StartInput, emits: Emits) -> None:
        emits[self.start](input)
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Запуск (пошагово)...", "green"))

    @action(emits=(start_auto, render_controls, render_status))
    def publish_start_auto(self, ctx: ViewContext, input: StartInput, emits: Emits) -> None:
        emits[self.start_auto](input)
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Автоматический режим...", "green"))

    @action(emits=(tick, render_controls, render_status))
    def publish_step(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Выполняется шаг...", "green"))

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](self._busy_controls())
        emits[self.render_status](StatusPresentation("Сброс...", "blue"))

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def render_step_ready(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_data](ctx.snapshot)
        emits[self.render_controls](self._step_ready_controls())
        emits[self.render_status](self._step_status(ctx.snapshot))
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
        emits[self.render_status](StatusPresentation(
            f"Готово! Простых чисел не больше {snap.n}: {len(snap.primes)}; "
            f"тиков: {snap.ticks}, шагов: {snap.steps}",
            "blue",
        ))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def render_idle(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_data](ctx.snapshot)
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](StatusPresentation("Сброшено. Введите n и нажмите «Старт»", "blue"))
        emits[self.ret_comp]()

    on_start_step = transition(source=idle, event=start_step_clicked, actions=(publish_start_step,), target=step_pending)
    on_start_auto = transition(source=idle, event=start_auto_clicked, actions=(publish_start_auto,), target=auto_running)
    on_step = transition(source=step_ready, event=step_clicked, actions=(publish_step,), target=step_pending)
    on_step_reset = transition(source=step_ready, event=reset_clicked, actions=(publish_reset,), target=reset_pending)
    on_completed_start_step = transition(source=completed, event=start_step_clicked, actions=(publish_start_step,), target=step_pending)
    on_completed_start_auto = transition(source=completed, event=start_auto_clicked, actions=(publish_start_auto,), target=auto_running)
    on_completed_reset = transition(source=completed, event=reset_clicked, actions=(publish_reset,), target=reset_pending)

    on_step_ready_draw_running = transition(source=step_ready, event=draw, guard=phase_running, actions=(apply_snapshot, render_step_ready), target=step_ready)
    on_step_ready_draw_completed = transition(source=step_ready, event=draw, guard=phase_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_step_ready_draw_otherwise = transition(source=step_ready, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)

    on_step_draw_running = transition(source=step_pending, event=draw, guard=phase_running, actions=(apply_snapshot, render_step_ready), target=step_ready)
    on_step_draw_completed = transition(source=step_pending, event=draw, guard=phase_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_step_draw_otherwise = transition(source=step_pending, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)
    on_auto_draw_running = transition(source=auto_running, event=draw, guard=phase_running, actions=(apply_snapshot, render_auto_step), target=auto_running)
    on_auto_draw_completed = transition(source=auto_running, event=draw, guard=phase_completed, actions=(apply_snapshot, render_completed), target=completed)
    on_auto_draw_otherwise = transition(source=auto_running, event=draw, otherwise=True, actions=(apply_snapshot, render_idle), target=idle)
    on_reset_draw = transition(source=reset_pending, event=draw, actions=(apply_snapshot, render_idle), target=idle)


__all__ = ["View", "ViewContext"]