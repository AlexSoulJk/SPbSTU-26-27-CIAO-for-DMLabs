from __future__ import annotations

from dataclasses import dataclass, field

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

from ..contracts import (
    DrawPayload,
    ShowDigitCommand,
    ShowResultCommand,
    StartPayload,
    StatusCommand,
)

@dataclass
class ViewContext(AutomatonContext):
    n: int = 0
    bits: tuple[int, ...] = field(default_factory=tuple)
    compute_steps: int = 0

class BinaryView(ViewAutomaton[ViewContext]):

    wait = State(initial=True)
    s_digit = State()
    s_result = State()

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

    @required_command(text="планирует следующий шаг отрисовки")
    def next_tick(self) -> None: ...

    @required_command(external=True, text="обновляет поле текущего N")
    def show_digit(self, cmd: ShowDigitCommand) -> None: ...

    @required_command(external=True, text="обновляет массив bits")
    def show_result(self, cmd: ShowResultCommand) -> None: ...

    @required_command(external=True, text="показывает финальный статус")
    def show_status(self, cmd: StatusCommand) -> None: ...

    @action(emit=start)
    def forward_start(self, ctx: ViewContext, payload: StartPayload, emit: Emit) -> None:
        emit(payload)

    @action(emit=ctrl_tick)
    def forward_step(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action
    def save_payload(self, ctx: ViewContext, payload: DrawPayload) -> None:
        ctx.n = payload.n
        ctx.bits = payload.bits
        ctx.compute_steps = payload.compute_steps

    @action(emit=show_digit)
    def emit_digit(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ShowDigitCommand(n=ctx.n, compute_steps=ctx.compute_steps))

    @action(emit=show_result)
    def emit_result(self, ctx: ViewContext, emit: Emit) -> None:
        emit(ShowResultCommand(bits=ctx.bits))

    @action(emit=show_status)
    def emit_status(self, ctx: ViewContext, cmd: StatusCommand, emit: Emit) -> None:
        emit(cmd)

    @action(emit=ret_comp)
    def emit_ret_comp(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=next_tick)
    def schedule_tick(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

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
        actions=(save_payload, emit_digit, schedule_tick),
        target=s_digit,
    )
    on_show_result = transition(
        source=s_digit,
        event=tick,
        actions=(emit_result, schedule_tick),
        target=s_result,
    )
    on_return = transition(
        source=s_result,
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

__all__ = ["BinaryView", "ViewContext"]