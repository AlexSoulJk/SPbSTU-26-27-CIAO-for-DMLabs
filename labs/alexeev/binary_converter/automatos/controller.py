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
    n: int = 0
    bits: list[int] = field(default_factory=list)
    idx: int = 0
    compute_steps: int = 0

class BinaryController(ControllerAutomaton[ControllerContext]):

    start_state = State(initial=True)
    check = State()
    wait = State()
    finish = State()

    @provided_command
    def start(self, payload: StartPayload) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command(text="передаёт текущее N и bits во View")
    def draw(self, payload: DrawPayload) -> None: ...

    @required_command(text="сигнализирует о завершении алгоритма")
    def done(self, cmd: StatusCommand) -> None: ...

    @guard(text="N > 0")
    def is_positive(self, ctx: ControllerContext) -> bool:
        return ctx.n > 0

    @action
    def initialize(self, ctx: ControllerContext, payload: StartPayload) -> None:
        ctx.n = max(0, int(payload.n))
        ctx.bits = []
        ctx.idx = 0
        ctx.compute_steps = 0

    @action(text="bits[idx] := N mod 2; N := N div 2; idx++")
    def calc_step(self, ctx: ControllerContext) -> None:
        ctx.bits.append(ctx.n % 2)
        ctx.n //= 2
        ctx.idx += 1
        ctx.compute_steps += 1

    @action(emit=draw)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(DrawPayload(n=ctx.n, bits=tuple(ctx.bits), compute_steps=ctx.compute_steps))

    @action(emit=done)
    def emit_done(self, ctx: ControllerContext, emit: Emit) -> None:
        binary_str = "".join(str(b) for b in reversed(ctx.bits)) or "0"
        emit(
            StatusCommand(
                text=f"Готово! Двоичный код: {binary_str}",
                finished=True,
                compute_steps=ctx.compute_steps,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize,),
        target=check,
    )
    on_calc = transition(
        source=check,
        event=tick,
        guard=is_positive,
        actions=(calc_step, emit_draw),
        target=wait,
    )
    on_finish = transition(
        source=check,
        event=tick,
        otherwise=True,
        actions=(emit_done,),
        target=finish,
    )
    on_ret_comp = transition(
        source=wait,
        event=ret_comp,
        target=check,
    )
    on_restart_from_check = transition(
        source=check,
        event=start,
        actions=(initialize,),
        target=check,
    )
    on_restart_from_wait = transition(
        source=wait,
        event=start,
        actions=(initialize,),
        target=check,
    )
    on_restart = transition(
        source=finish,
        event=start,
        actions=(initialize,),
        target=check,
    )

__all__ = ["BinaryController", "ControllerContext"]