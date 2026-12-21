"""Controller автомата Окучивания (MakeHeap)."""
from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import HeapInput, HeapSnapshot, Phase


@dataclass
class HeapContext(AutomatonContext):
    original: tuple[int, ...] = ()
    values: list[int] = field(default_factory=list)
    n: int = 0
    i: int = 0
    l: int = 0
    r: int = 0
    m: int = 0
    swapped: bool = False
    ticks: int = 0
    mode: str = "step"
    next_phase: Phase = Phase.IDLE


class HeapController(ControllerAutomaton[HeapContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, data: HeapInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, snap: HeapSnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard
    def is_valid_step(self, ctx: HeapContext, data: HeapInput) -> bool:
        return len(data.values) > 0 and data.mode == "step"

    @guard
    def is_valid_auto(self, ctx: HeapContext, data: HeapInput) -> bool:
        return len(data.values) > 0 and data.mode == "auto"

    @guard
    def is_run_step(self, ctx: HeapContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "step"

    @guard
    def is_run_auto(self, ctx: HeapContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "auto"

    @guard
    def is_done(self, ctx: HeapContext) -> bool:
        return ctx.next_phase is Phase.DONE

    @action
    def init_heap(self, ctx: HeapContext, data: HeapInput) -> None:
        ctx.original = tuple(data.values)
        ctx.values = list(data.values)
        ctx.n = len(ctx.values)
        ctx.i = ctx.n // 2
        ctx.l = 0
        ctx.r = 0
        ctx.m = 0
        ctx.swapped = False
        ctx.ticks = 0
        ctx.mode = data.mode
        ctx.next_phase = Phase.RUN

    @action
    def reject_invalid(self, ctx: HeapContext, data: HeapInput) -> None:
        ctx.next_phase = Phase.IDLE
        ctx.ticks = 0

    @action
    def step_down(self, ctx: HeapContext) -> None:
        if ctx.i < 1:
            ctx.next_phase = Phase.DONE
            return
        ctx.l = 2 * ctx.i
        ctx.r = 2 * ctx.i + 1
        ctx.m = ctx.i
        if ctx.l <= ctx.n and ctx.values[ctx.l - 1] > ctx.values[ctx.m - 1]:
            ctx.m = ctx.l
        if ctx.r <= ctx.n and ctx.values[ctx.r - 1] > ctx.values[ctx.m - 1]:
            ctx.m = ctx.r
        ctx.ticks += 1
        if ctx.i != ctx.m:
            ctx.values[ctx.i - 1], ctx.values[ctx.m - 1] = (
                ctx.values[ctx.m - 1],
                ctx.values[ctx.i - 1],
            )
            ctx.i = ctx.m
            ctx.swapped = True
            ctx.ticks += 1
        else:
            ctx.i -= 1
            ctx.swapped = False
            if ctx.i < 1:
                ctx.next_phase = Phase.DONE

    @action
    def clear_heap(self, ctx: HeapContext) -> None:
        ctx.values = list(ctx.original)
        ctx.i = ctx.n // 2
        ctx.l = 0
        ctx.r = 0
        ctx.m = 0
        ctx.swapped = False
        ctx.ticks = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: HeapContext, emit: Emit) -> None:
        emit(
            HeapSnapshot(
                values=tuple(ctx.values),
                i=ctx.i, l=ctx.l, r=ctx.r, m=ctx.m,
                swapped=ctx.swapped, ticks=ctx.ticks,
                phase=ctx.next_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: HeapContext, emit: Emit) -> None:
        emit()

    on_start_step = transition(
        source=idle, event=start, guard=is_valid_step,
        actions=(init_heap, send_snap), target=wait,
    )
    on_start_auto = transition(
        source=idle, event=start, guard=is_valid_auto,
        actions=(init_heap, send_snap), target=wait,
    )
    on_start_invalid = transition(
        source=idle, event=start, otherwise=True,
        actions=(reject_invalid, send_snap), target=wait,
    )
    on_tick = transition(
        source=ready, event=tick,
        actions=(step_down, send_snap), target=wait,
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
        actions=(clear_heap, send_snap), target=wait,
    )
    on_reset_2 = transition(
        source=completed, event=reset,
        actions=(clear_heap, send_snap), target=wait,
    )
    on_fin_1 = transition(source=idle, event=finish, target=done)
    on_fin_2 = transition(source=ready, event=finish, target=done)
    on_fin_3 = transition(source=completed, event=finish, target=done)