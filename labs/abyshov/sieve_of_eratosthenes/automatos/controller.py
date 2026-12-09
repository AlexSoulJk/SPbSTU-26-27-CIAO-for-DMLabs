"""Решето из отчёта: B, min(B), y := x², удаление кратных."""

from __future__ import annotations

from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, Emit, State,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame


@dataclass
class ControllerContext(AutomatonContext):
    n: int = 0
    B: set[int] = field(default_factory=set)
    primes: list[int] = field(default_factory=list)
    x: int | None = None
    y: int | None = None
    removed: int | None = None
    was_present: bool = False
    tick_count: int = 0
    phase: str = "initial"


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    wait_init = State()
    check_outer = State()
    wait_prime = State()
    check_inner = State()
    wait_multiple = State()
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

    @guard(text="B != empty")
    def has_numbers(self, ctx: ControllerContext) -> bool:
        return bool(ctx.B)

    @guard(text="y <= n")
    def has_multiple(self, ctx: ControllerContext) -> bool:
        return ctx.y <= ctx.n

    @action(text="n := input; B := {2..n}")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.n = request.n
        ctx.B = set(range(2, ctx.n + 1))
        ctx.primes = []
        ctx.x = ctx.y = ctx.removed = None
        ctx.was_present = False
        ctx.tick_count = 0
        ctx.phase = "initial"

    @action(text="x := min(B); yield x; B := B - {x}; y := x²")
    def choose_prime(self, ctx: ControllerContext) -> None:
        ctx.x = min(ctx.B)
        ctx.primes.append(ctx.x)
        ctx.B.remove(ctx.x)
        ctx.y = ctx.x ** 2
        ctx.removed = None
        ctx.was_present = False
        ctx.phase = "prime"

    @action(text="B := B - {y}; y := y + x")
    def remove_multiple(self, ctx: ControllerContext) -> None:
        ctx.removed = ctx.y
        ctx.was_present = ctx.y in ctx.B
        ctx.B.discard(ctx.y)
        ctx.y += ctx.x
        ctx.phase = "multiple"

    @staticmethod
    def _frame(ctx: ControllerContext) -> Frame:
        return Frame(ctx.n, frozenset(ctx.B), tuple(ctx.primes), ctx.x, ctx.y,
                     ctx.removed, ctx.was_present, ctx.tick_count, ctx.phase)

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=wait_init)
    on_restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait_init)

    on_initial_ack = transition(source=wait_init, event=ret_comp, actions=(schedule,), target=check_outer)
    on_prime = transition(source=check_outer, event=tick, guard=has_numbers,
                          actions=(count_tick, choose_prime, publish), target=wait_prime)
    on_finish = transition(source=check_outer, event=tick, otherwise=True,
                           actions=(count_tick, mark_done, publish_done), target=completed)
    on_prime_ack = transition(source=wait_prime, event=ret_comp, actions=(schedule,), target=check_inner)
    on_multiple = transition(source=check_inner, event=tick, guard=has_multiple,
                             actions=(count_tick, remove_multiple, publish), target=wait_multiple)
    on_multiple_ack = transition(source=wait_multiple, event=ret_comp, actions=(schedule,), target=check_inner)
    on_inner_end = transition(source=check_inner, event=tick, otherwise=True,
                              actions=(count_tick, schedule), target=check_outer)
