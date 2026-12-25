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

from ..contracts import DrawPayload, ShowResultCommand, StartPayload, StatusCommand

@dataclass
class ViewContext(AutomatonContext):
    x: tuple[int, ...] = ()
    d: int = 0
    index: int = 0
    current_bit: int = 0
    compute_steps: int = 0

class TupleIndexView(ViewAutomaton[ViewContext]):

    wait = State(initial=True)
    show = State()

    @provided_command(external=True)
    def start_clicked(self, payload: StartPayload) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command
    def draw(self, payload: DrawPayload) -> None: ...

    @provided_command
    def done(self, cmd: StatusCommand) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def start(self, payload: StartPayload) -> None: ...

    @required_command
    def ctrl_tick(self) -> None: ...

    @required_command(text="возвращает управление Controller")
    def ret_comp(self) -> None: ...

    @required_command(text="планирует возврат из состояния show")
    def next_tick(self) -> None: ...

    @required_command(external=True, text="отображает кортеж x и номер d")
    def show_result(self, cmd: ShowResultCommand) -> None: ...

    @required_command(external=True, text="отображает статус вычисления")
    def show_status(self, cmd: StatusCommand) -> None: ...

    @action(emit=start)
    def forward_start(self, ctx: ViewContext, payload: StartPayload, emit: Emit) -> None:
        emit(payload)

    @action(emit=ctrl_tick)
    def forward_step(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action
    def save_payload(self, ctx: ViewContext, payload: DrawPayload) -> None:
        ctx.x = payload.x
        ctx.d = payload.d
        ctx.index = payload.index
        ctx.current_bit = payload.current_bit
        ctx.compute_steps = payload.compute_steps

    @action(emit=show_result)
    def emit_result(self, ctx: ViewContext, emit: Emit) -> None:
        emit(
            ShowResultCommand(
                x=ctx.x,
                d=ctx.d,
                index=ctx.index,
                current_bit=ctx.current_bit,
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

    on_start_clicked = transition(
        source=wait,
        event=start_clicked,
        actions=(forward_start,),
        target=wait,
    )
    on_step_clicked = transition(
        source=wait,
        event=step_clicked,
        actions=(forward_step,),
        target=wait,
    )
    on_draw = transition(
        source=wait,
        event=draw,
        actions=(save_payload, emit_result, schedule_tick),
        target=show,
    )
    on_return = transition(
        source=show,
        event=tick,
        actions=(emit_ret_comp,),
        target=wait,
    )
    on_done = transition(
        source=wait,
        event=done,
        actions=(emit_status,),
        target=wait,
    )

__all__ = ["TupleIndexView", "ViewContext"]