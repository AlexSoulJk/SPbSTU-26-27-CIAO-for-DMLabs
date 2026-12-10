"""Автомат Controller алгоритма Сортировка пузырьком."""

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

from ..contracts import BubbleSnapshot, StartInput


@dataclass
class BubbleContext(AutomatonContext):
    values: list[int] = field(default_factory=list)
    n: int = 0
    i: int = 0
    j: int = 0
    swapped: bool = False


class BubbleController(ControllerAutomaton[BubbleContext]):
    start_state = State(initial=True)
    init = State()
    check_outer = State()
    check_inner = State()
    compare = State()
    wait = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, snapshot: BubbleSnapshot) -> None: ...

    @guard
    def has_outer(self, ctx: BubbleContext) -> bool:
        return ctx.i < ctx.n - 1

    @guard
    def has_inner(self, ctx: BubbleContext) -> bool:
        return ctx.j < ctx.n - ctx.i - 1

    @guard
    def need_swap(self, ctx: BubbleContext) -> bool:
        return ctx.values[ctx.j] > ctx.values[ctx.j + 1]

    @action
    def initialize(self, ctx: BubbleContext, request: StartInput) -> None:
        ctx.values = list(request.values)
        ctx.n = len(ctx.values)
        ctx.i = 0
        ctx.j = 0
        ctx.swapped = False

    @action
    def begin_inner(self, ctx: BubbleContext) -> None:
        ctx.j = 0

    @action
    def end_inner(self, ctx: BubbleContext) -> None:
        ctx.i += 1

    @action
    def swap_and_advance(self, ctx: BubbleContext) -> None:
        ctx.values[ctx.j], ctx.values[ctx.j + 1] = ctx.values[ctx.j + 1], ctx.values[ctx.j]
        ctx.swapped = True
        ctx.j += 1

    @action
    def keep_and_advance(self, ctx: BubbleContext) -> None:
        ctx.swapped = False
        ctx.j += 1

    @action(emit=next_tick)
    def schedule_tick(self, ctx: BubbleContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: BubbleContext, emit: Emit) -> None:
        emit(
            BubbleSnapshot(
                values=tuple(ctx.values),
                i=ctx.i,
                compared_pair=(ctx.j - 1, ctx.j),
                swapped=ctx.swapped,
                finished=False,
            )
        )

    @action(emit=draw)
    def publish_final(self, ctx: BubbleContext, emit: Emit) -> None:
        emit(
            BubbleSnapshot(
                values=tuple(ctx.values),
                i=ctx.n,
                compared_pair=None,
                swapped=False,
                finished=True,
            )
        )

    on_start = transition(
        source=start_state,
        event=start,
        actions=(initialize, schedule_tick),
        target=init,
    )
    on_init = transition(
        source=init,
        event=tick,
        actions=(schedule_tick,),
        target=check_outer,
    )
    outer_continue = transition(
        source=check_outer,
        event=tick,
        guard=has_outer,
        actions=(begin_inner, schedule_tick),
        target=check_inner,
    )
    outer_done = transition(
        source=check_outer,
        event=tick,
        otherwise=True,
        actions=(publish_final,),
        target=finish,
    )
    inner_continue = transition(
        source=check_inner,
        event=tick,
        guard=has_inner,
        actions=(schedule_tick,),
        target=compare,
    )
    inner_done = transition(
        source=check_inner,
        event=tick,
        otherwise=True,
        actions=(end_inner, schedule_tick),
        target=check_outer,
    )
    compare_swap = transition(
        source=compare,
        event=tick,
        guard=need_swap,
        actions=(swap_and_advance, publish_step),
        target=wait,
    )
    compare_keep = transition(
        source=compare,
        event=tick,
        otherwise=True,
        actions=(keep_and_advance, publish_step),
        target=wait,
    )
    after_draw = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=check_inner,
    )
