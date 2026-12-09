"""Алгоритм Евклида: проверка b > 0 на каждом tick."""

from __future__ import annotations

from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, Emit, State,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame


@dataclass
class ControllerContext(AutomatonContext):
    a: int = 0
    b: int = 0
    r: int | None = None
    previous: tuple[int, int] | None = None
    iterations: int = 0
    tick_count: int = 0
    phase: str = "initial"


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    wait_init = State()
    check = State()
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

    @guard(text="b > 0")
    def has_remainder(self, ctx: ControllerContext) -> bool:
        return ctx.b > 0

    @action(text="a, b := input")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.a, ctx.b = request.a, request.b
        ctx.r = ctx.previous = None
        ctx.iterations = ctx.tick_count = 0
        ctx.phase = "initial"

    @action(text="r := a mod b; a := b; b := r")
    def calculate(self, ctx: ControllerContext) -> None:
        ctx.previous = (ctx.a, ctx.b)
        ctx.r = ctx.a % ctx.b
        ctx.a, ctx.b = ctx.b, ctx.r
        ctx.iterations += 1
        ctx.phase = "division"

    @staticmethod
    def _frame(ctx: ControllerContext) -> Frame:
        return Frame(ctx.a, ctx.b, ctx.r, ctx.previous, ctx.iterations, ctx.tick_count, ctx.phase)

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=wait_init)
    on_restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait_init)

    on_initial_ack = transition(source=wait_init, event=ret_comp, actions=(schedule,), target=check)
    on_divide = transition(source=check, event=tick, guard=has_remainder,
                           actions=(count_tick, calculate, publish), target=wait)
    on_finish = transition(source=check, event=tick, otherwise=True,
                           actions=(count_tick, mark_done, publish_done), target=completed)
    on_ack = transition(source=wait, event=ret_comp, actions=(schedule,), target=check)
