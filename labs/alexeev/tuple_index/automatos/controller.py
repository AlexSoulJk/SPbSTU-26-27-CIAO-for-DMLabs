from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ControllerAutomaton,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import DrawPayload, StartPayload, StatusCommand

@dataclass
class ControllerContext(AutomatonContext):
    x: list[int] = field(default_factory=list)
    n: int = 0
    d: int = 0
    i: int = 0
    last_bit: int = 0
    compute_steps: int = 0

class TupleIndexController(ControllerAutomaton[ControllerContext]):

    start_state = State(initial=True)
    loop = State()
    wait = State()
    finish = State()

    @provided_command
    def start(self, payload: StartPayload) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command(text="передаёт кортеж x и текущее значение d во View")
    def draw(self, payload: DrawPayload) -> None: ...

    @required_command(text="сигнализирует о завершении вычисления")
    def done(self, cmd: StatusCommand) -> None: ...

    @guard(text="i < n")
    def has_next_element(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.n

    @action
    def initialize(self, ctx: ControllerContext, payload: StartPayload) -> None:
        ctx.x = list(payload.values)
        ctx.n = len(ctx.x)
        ctx.d = 0
        ctx.i = 0
        ctx.last_bit = 0
        ctx.compute_steps = 0

    @action(text="d := 2 * d + x[i]; i++")
    def horner_step(self, ctx: ControllerContext) -> None:
        bit = ctx.x[ctx.i]
        ctx.d = 2 * ctx.d + bit
        ctx.last_bit = bit
        ctx.i += 1
        ctx.compute_steps += 1

    @action(emit=draw)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            DrawPayload(
                x=tuple(ctx.x),
                d=ctx.d,
                index=ctx.i,
                current_bit=ctx.last_bit,
                compute_steps=ctx.compute_steps,
            )
        )

    @action(emit=done)
    def emit_done(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            StatusCommand(
                text=f"Готово! Номер кортежа d = {ctx.d}",
                finished=True,
                compute_steps=ctx.compute_steps,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize,),
        target=loop,
    )
    on_step = transition(
        source=loop,
        event=tick,
        guard=has_next_element,
        actions=(horner_step, emit_draw),
        target=wait,
    )
    on_finish = transition(
        source=loop,
        event=tick,
        otherwise=True,
        actions=(emit_done,),
        target=finish,
    )
    on_ret_comp = transition(
        source=wait,
        event=ret_comp,
        target=loop,
    )
    on_restart_from_loop = transition(
        source=loop,
        event=start,
        actions=(initialize,),
        target=loop,
    )
    on_restart_from_wait = transition(
        source=wait,
        event=start,
        actions=(initialize,),
        target=loop,
    )
    on_restart_from_finish = transition(
        source=finish,
        event=start,
        actions=(initialize,),
        target=loop,
    )

__all__ = ["ControllerContext", "TupleIndexController"]