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

from ..contracts import (
    StartInput,
    BinarySnapshot,
    Completion,
)


@dataclass
class ControllerContext(AutomatonContext):
    N0: int = 0
    N: int = 0

    bits: list = field(default_factory=list)

    idx: int = 0
    tick_count: int = 0


class BinaryController(
    ControllerAutomaton[ControllerContext]
):
    start_state = State(initial=True)
    check = State()
    wait = State()
    finish = State()

    # ---------- Provided commands ----------

    @provided_command
    def start(self, data: StartInput) -> None:
        pass

    @provided_command
    def tick(self) -> None:
        pass

    @provided_command
    def ret_comp(self) -> None:
        pass

    @provided_command
    def reset(self) -> None:
        pass

    # ---------- Required commands ----------

    @required_command
    def next_tick(self) -> None:
        pass

    @required_command
    def draw(self, frame: BinarySnapshot) -> None:
        pass

    @required_command
    def done(self, result: Completion) -> None:
        pass

    # ---------- Guards ----------

    @guard
    def has_digits(
        self,
        ctx: ControllerContext,
    ) -> bool:
        return ctx.N > 0

    # ---------- Actions ----------

    @action(emit=next_tick)
    def initialize(
        self,
        ctx: ControllerContext,
        data: StartInput,
        emit: Emit,
    ) -> None:
        ctx.N0 = data.N
        ctx.N = data.N

        ctx.bits = []
        ctx.idx = 0
        ctx.tick_count = 0

        emit()

    @action(emit=draw)
    def calculate_digit(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        digit = ctx.N % 2

        ctx.bits.append(digit)

        ctx.N = ctx.N // 2

        ctx.idx += 1

        frame = BinarySnapshot(
            N0=ctx.N0,
            N=ctx.N,
            bits=tuple(ctx.bits),
            idx=ctx.idx,
            tick_count=ctx.tick_count,
            view_tick_count=2 * ctx.idx,
        )

        emit(frame)

    @action(emit=next_tick)
    def continue_calculation(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        emit()

    @action(emit=done)
    def finish_calculation(
        self,
        ctx: ControllerContext,
        emit: Emit,
    ) -> None:
        ctx.tick_count += 1

        result = Completion(
            N0=ctx.N0,
            bits=tuple(ctx.bits),
            tick_count=ctx.tick_count,
            view_tick_count=2 * ctx.idx,
        )

        emit(result)

    @action
    def clear(
        self,
        ctx: ControllerContext,
    ) -> None:
        ctx.N0 = 0
        ctx.N = 0

        ctx.bits = []

        ctx.idx = 0
        ctx.tick_count = 0

    # ---------- Transitions ----------

    t_start = transition(
        source=start_state,
        event=start,
        target=check,
        actions=(initialize,),
    )

    t_calculate = transition(
        source=check,
        event=tick,
        target=wait,
        guard=has_digits,
        actions=(calculate_digit,),
    )

    t_finish = transition(
        source=check,
        event=tick,
        target=finish,
        otherwise=True,
        actions=(finish_calculation,),
    )

    t_continue = transition(
        source=wait,
        event=ret_comp,
        target=check,
        actions=(continue_calculation,),
    )

    t_reset_start = transition(
        source=start_state,
        event=reset,
        target=start_state,
        actions=(clear,),
    )

    t_reset_wait = transition(
        source=wait,
        event=reset,
        target=start_state,
        actions=(clear,),
    )

    t_reset_finish = transition(
        source=finish,
        event=reset,
        target=start_state,
        actions=(clear,),
    )