"""Controller автомата Кода Грея ."""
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
    G: list[int] = field(default_factory=list)
    i: int = 1
    p: int = 0
    q: int = 1
    j: int = 1
    step: int = 0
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

    @guard
    def is_run(self, ctx: GrayContext) -> bool:
        return ctx.next_phase is Phase.RUN

    @guard
    def is_done(self, ctx: GrayContext) -> bool:
        return ctx.next_phase is Phase.DONE

    @action
    def init_gray(self, ctx: GrayContext, data: GrayInput) -> None:
        n = max(1, min(data.n, 8))
        ctx.n = n
        ctx.G = [0] * n
        ctx.i = 1
        ctx.p = 0
        ctx.q = 1
        ctx.j = 1
        ctx.step = 0
        ctx.next_phase = Phase.RUN

    @action
    def compute_q_and_flip(self, ctx: GrayContext) -> None:
        # Q(i): ищем позицию младшей единицы
        j = ctx.i
        q = 1
        while j % 2 == 0:
            j = j // 2
            q += 1
        ctx.q = q
        ctx.p = ctx.n + 1 - q
        ctx.G[ctx.p - 1] = 1 - ctx.G[ctx.p - 1]
        ctx.i += 1
        ctx.step += 1
        if ctx.i > (1 << ctx.n) - 1:
            ctx.next_phase = Phase.DONE

    @action
    def clear_gray(self, ctx: GrayContext) -> None:
        ctx.G = [0] * ctx.n
        ctx.i = 1
        ctx.p = 0
        ctx.q = 1
        ctx.j = 1
        ctx.step = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: GrayContext, emit: Emit) -> None:
        emit(
            GraySnapshot(
                n=ctx.n,
                G=tuple(ctx.G),
                i=ctx.i,
                p=ctx.p,
                q=ctx.q,
                j=ctx.j,
                step=ctx.step,
                phase=ctx.next_phase,
            )
        )

    on_start = transition(
        source=idle, event=start,
        actions=(init_gray, send_snap), target=wait,
    )
    on_tick = transition(
        source=ready, event=tick,
        actions=(compute_q_and_flip, send_snap), target=wait,
    )
    on_ret_run = transition(
        source=wait, event=ret_comp, guard=is_run, target=ready,
    )
    on_ret_done = transition(
        source=wait, event=ret_comp, guard=is_done, target=completed,
    )
    on_ret_idle = transition(
        source=wait, event=ret_comp, otherwise=True, target=idle,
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