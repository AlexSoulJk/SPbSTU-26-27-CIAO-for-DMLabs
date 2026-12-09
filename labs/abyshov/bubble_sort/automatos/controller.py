"""Сортировка пузырьком: отдельные tick для трёх условий из отчёта."""

from __future__ import annotations

from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, Emit, State,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame


@dataclass
class ControllerContext(AutomatonContext):
    n: int = 0
    A: list[int] = field(default_factory=list)
    i: int = 0
    j: int = 0
    temp: int = 0
    compared: tuple[int, int] | None = None
    before: tuple[int, int] | None = None
    swapped: bool = False
    comparisons: int = 0
    swaps: int = 0
    tick_count: int = 0
    phase: str = "initial"


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    wait_init = State()
    check_outer = State()
    check_inner = State()
    compare = State()
    wait = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def schedule_tick(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @required_command
    def done(self, frame: Frame) -> None: ...

    @action(emit=schedule_tick)
    def schedule(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(text="tick_count := tick_count + 1")
    def count_tick(self, ctx: ControllerContext) -> None:
        ctx.tick_count += 1

    @action(emit=draw)
    def publish(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(self._frame(ctx))

    @action(emit=done)
    def publish_done(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(self._frame(ctx))

    @action
    def mark_done(self, ctx: ControllerContext) -> None:
        ctx.phase = "done"

    @guard(text="i < n - 1")
    def has_pass(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.n - 1

    @guard(text="j < n - i - 1")
    def has_pair(self, ctx: ControllerContext) -> bool:
        return ctx.j < ctx.n - ctx.i - 1

    @guard(text="A[j] > A[j+1]")
    def needs_swap(self, ctx: ControllerContext) -> bool:
        return ctx.A[ctx.j] > ctx.A[ctx.j + 1]

    @action(text="A := input; n := len(A); i := 0")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.A = list(request.values)
        ctx.n = len(ctx.A)
        ctx.i = ctx.j = ctx.temp = 0
        ctx.compared = ctx.before = None
        ctx.comparisons = ctx.swaps = ctx.tick_count = 0
        ctx.swapped = False
        ctx.phase = "initial"

    @action(text="j := 0")
    def begin_pass(self, ctx: ControllerContext) -> None:
        ctx.j = 0

    @action(text="i := i + 1")
    def finish_pass(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action
    def remember_pair(self, ctx: ControllerContext) -> None:
        ctx.compared = (ctx.j, ctx.j + 1)
        ctx.before = (ctx.A[ctx.j], ctx.A[ctx.j + 1])
        ctx.comparisons += 1
        ctx.swapped = False

    @action(text="temp := A[j]; A[j] := A[j+1]; A[j+1] := temp")
    def swap(self, ctx: ControllerContext) -> None:
        ctx.temp = ctx.A[ctx.j]
        ctx.A[ctx.j] = ctx.A[ctx.j + 1]
        ctx.A[ctx.j + 1] = ctx.temp
        ctx.swapped = True
        ctx.swaps += 1

    @action(text="j := j + 1")
    def advance(self, ctx: ControllerContext) -> None:
        ctx.j += 1
        ctx.phase = "compare"

    @staticmethod
    def _frame(ctx: ControllerContext) -> Frame:
        return Frame(tuple(ctx.A), ctx.i, ctx.j, ctx.compared, ctx.before, ctx.swapped,
                     ctx.comparisons, ctx.swaps, ctx.tick_count, ctx.phase)

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=wait_init)
    on_restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait_init)

    on_initial_ack = transition(source=wait_init, event=ret_comp, actions=(schedule,), target=check_outer)
    on_outer = transition(source=check_outer, event=tick, guard=has_pass,
                          actions=(count_tick, begin_pass, schedule), target=check_inner)
    on_finish = transition(source=check_outer, event=tick, otherwise=True,
                           actions=(count_tick, mark_done, publish_done), target=completed)
    on_inner = transition(source=check_inner, event=tick, guard=has_pair,
                          actions=(count_tick, schedule), target=compare)
    on_pass_end = transition(source=check_inner, event=tick, otherwise=True,
                             actions=(count_tick, finish_pass, schedule), target=check_outer)
    on_swap = transition(source=compare, event=tick, guard=needs_swap,
                         actions=(count_tick, remember_pair, swap, advance, publish), target=wait)
    on_no_swap = transition(source=compare, event=tick, otherwise=True,
                            actions=(count_tick, remember_pair, advance, publish), target=wait)
    on_ack = transition(source=wait, event=ret_comp, actions=(schedule,), target=check_inner)
