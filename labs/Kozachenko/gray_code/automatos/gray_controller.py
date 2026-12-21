"""Controller автомата Кода Грея (1.3.4)."""
from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import GrayInput, GraySnapshot, Phase


@dataclass
class GrayContext(AutomatonContext):
    n: int = 3
    codes: list[str] = field(default_factory=list)
    G: list[int] = field(default_factory=list)
    i: int = 1
    p: int = 0
    ticks: int = 0
    mode: str = "step"
    next_phase: Phase = Phase.IDLE


class GrayController(ControllerAutomaton[GrayContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, data: GrayInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, snap: GraySnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard
    def is_valid_step(self, ctx: GrayContext, data: GrayInput) -> bool:
        return 1 <= data.n <= 8 and data.mode == "step"

    @guard
    def is_valid_auto(self, ctx: GrayContext, data: GrayInput) -> bool:
        return 1 <= data.n <= 8 and data.mode == "auto"

    @guard
    def is_run_step(self, ctx: GrayContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "step"

    @guard
    def is_run_auto(self, ctx: GrayContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "auto"

    @guard
    def is_done(self, ctx: GrayContext) -> bool:
        return ctx.next_phase is Phase.DONE

    @action
    def init_gray(self, ctx: GrayContext, data: GrayInput) -> None:
        ctx.n = data.n
        ctx.mode = data.mode
        ctx.G = [0] * ctx.n
        ctx.codes = ["0" * ctx.n]
        ctx.i = 1
        ctx.p = 0
        ctx.ticks = 0
        ctx.next_phase = Phase.RUN

    @action
    def reject_invalid(self, ctx: GrayContext, data: GrayInput) -> None:
        ctx.next_phase = Phase.IDLE
        ctx.ticks = 0

    @action
    def compute_q_and_flip(self, ctx: GrayContext) -> None:
        j = ctx.i
        q = 1
        ctx.ticks += 1
        while j % 2 == 0:
            j = j // 2
            q += 1
            ctx.ticks += 1
        ctx.p = ctx.n + 1 - q
        ctx.G[ctx.p - 1] = 1 - ctx.G[ctx.p - 1]
        ctx.codes.append("".join(str(b) for b in ctx.G))
        ctx.i += 1
        if ctx.i > (1 << ctx.n) - 1:
            ctx.next_phase = Phase.DONE

    @action
    def clear_gray(self, ctx: GrayContext) -> None:
        ctx.G = [0] * ctx.n
        ctx.codes = ["0" * ctx.n]
        ctx.i = 1
        ctx.p = 0
        ctx.ticks = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: GrayContext, emit: Emit) -> None:
        emit(
            GraySnapshot(
                n=ctx.n,
                codes=tuple(ctx.codes),
                current=len(ctx.codes) - 1,
                i=ctx.i,
                p=ctx.p,
                ticks=ctx.ticks,
                phase=ctx.next_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: GrayContext, emit: Emit) -> None:
        emit()

    on_start_step = transition(
        source=idle, event=start, guard=is_valid_step,
        actions=(init_gray, send_snap), target=wait,
    )
    on_start_auto = transition(
        source=idle, event=start, guard=is_valid_auto,
        actions=(init_gray, send_snap), target=wait,
    )
    on_start_invalid = transition(
        source=idle, event=start, otherwise=True,
        actions=(reject_invalid, send_snap), target=wait,
    )
    on_tick = transition(
        source=ready, event=tick,
        actions=(compute_q_and_flip, send_snap), target=wait,
    )
    on_ret_run_step = transition(
        source=wait, event=ret_comp, guard=is_run_step,
        actions=(), target=ready,
    )
    on_ret_run_auto = transition(
        source=wait, event=ret_comp, guard=is_run_auto,
        actions=(schedule_next,), target=ready,
    )
    on_ret_done = transition(
        source=wait, event=ret_comp, guard=is_done,
        target=completed,
    )
    on_ret_idle = transition(
        source=wait, event=ret_comp, otherwise=True,
        target=idle,
    )
    on_reset_1 = transition(
        source=ready, event=reset,
        actions=(clear_gray, send_snap), target=wait,
    )
    on_reset_2 = transition(
        source=completed, event=reset,
        actions=(clear_gray, send_snap), target=wait,
    )
    on_fin_1 = transition(source=idle, event=finish, target=done)
    on_fin_2 = transition(source=ready, event=finish, target=done)
    on_fin_3 = transition(source=completed, event=finish, target=done)