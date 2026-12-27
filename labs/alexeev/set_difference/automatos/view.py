from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    Emit,
    State,
    ViewAutomaton,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import ShowStepCommand, StartPayload, StatusCommand, StepPayload

@dataclass
class ViewContext(AutomatonContext):
    a: tuple[int, ...] = ()
    b: tuple[int, ...] = ()
    i: int = 0
    j: int = 0
    action_name: str = ""
    value: int | None = None
    compute_steps: int = 0

class SetDifferenceView(ViewAutomaton[ViewContext]):

    wait = State(initial=True)
    show_step = State()

    @provided_command(external=True)
    def start_clicked(self, payload: StartPayload) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command
    def draw_step(self, payload: StepPayload) -> None: ...

    @provided_command
    def done(self, cmd: StatusCommand) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def start(self, payload: StartPayload) -> None: ...

    @required_command
    def ctrl_tick(self) -> None: ...

    @required_command(text="возвращает подтверждение Controller")
    def ret_comp(self) -> None: ...

    @required_command(text="планирует возврат из состояния show_step")
    def next_tick(self) -> None: ...

    @required_command(external=True, text="обновляет подсветку и лог шага")
    def show_step_cmd(self, cmd: ShowStepCommand) -> None: ...

    @required_command(external=True, text="обновляет статус завершения")
    def show_status(self, cmd: StatusCommand) -> None: ...

    @action(emit=start)
    def forward_start(self, ctx: ViewContext, payload: StartPayload, emit: Emit) -> None:
        emit(payload)

    @action(emit=ctrl_tick)
    def forward_step(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action
    def save_step(self, ctx: ViewContext, payload: StepPayload) -> None:
        ctx.a = payload.a
        ctx.b = payload.b
        ctx.i = payload.i
        ctx.j = payload.j
        ctx.action_name = payload.action
        ctx.value = payload.value
        ctx.compute_steps = payload.compute_steps

    @action(emit=show_step_cmd)
    def emit_show_step(self, ctx: ViewContext, emit: Emit) -> None:
        emit(
            ShowStepCommand(
                a=ctx.a,
                b=ctx.b,
                i=ctx.i,
                j=ctx.j,
                action=ctx.action_name,
                value=ctx.value,
                compute_steps=ctx.compute_steps,
            )
        )

    @action(emit=next_tick)
    def schedule_tick(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=ret_comp)
    def emit_ret_comp(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=show_status)
    def emit_status(self, ctx: ViewContext, cmd: StatusCommand, emit: Emit) -> None:
        emit(cmd)

    on_start_clicked = transition(source=wait, event=start_clicked, actions=(forward_start,), target=wait)
    on_step_clicked = transition(source=wait, event=step_clicked, actions=(forward_step,), target=wait)
    on_draw_step = transition(
        source=wait,
        event=draw_step,
        actions=(save_step, emit_show_step, schedule_tick),
        target=show_step,
    )
    on_return = transition(source=show_step, event=tick, actions=(emit_ret_comp,), target=wait)
    on_done = transition(source=wait, event=done, actions=(emit_status,), target=wait)

__all__ = ["SetDifferenceView", "ViewContext"]