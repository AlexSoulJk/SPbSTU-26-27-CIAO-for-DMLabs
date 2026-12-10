"""Автомат Евклида: одна операция деления с остатком на событие tick."""
from __future__ import annotations

from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, Emit, State,
                  action, guard, provided_command, required_command, transition)
from ..contracts import Iteration, Phase, Snapshot, StartInput


@dataclass
class EuclidContext(AutomatonContext):
    initial_a: int = 0
    initial_b: int = 0
    a: int = 0
    b: int = 0
    tick_count: int = 0
    history: tuple[Iteration, ...] = ()
    phase: Phase = Phase.IDLE


class EuclidController(ControllerAutomaton[EuclidContext]):
    idle = State(initial=True)
    ready = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @action
    def initialize(self, ctx: EuclidContext, request: StartInput) -> None:
        ctx.initial_a = ctx.a = request.a
        ctx.initial_b = ctx.b = request.b
        ctx.tick_count = 0
        ctx.history = ()
        ctx.phase = Phase.RUNNING

    @action(text="q, r := divmod(a, b); a := b; b := r")
    def divide(self, ctx: EuclidContext) -> None:
        # В ready делитель b всегда положителен.
        q, r = divmod(ctx.a, ctx.b)
        ctx.tick_count += 1
        ctx.history += (Iteration(ctx.tick_count, ctx.a, ctx.b, q, r),)
        ctx.a, ctx.b = ctx.b, r
        ctx.phase = Phase.COMPLETED if r == 0 else Phase.RUNNING

    @action
    def clear(self, ctx: EuclidContext) -> None:
        ctx.initial_a = ctx.initial_b = ctx.a = ctx.b = ctx.tick_count = 0
        ctx.history = ()
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: EuclidContext, emit: Emit) -> None:
        emit(Snapshot(ctx.initial_a, ctx.initial_b, ctx.a, ctx.b,
                      ctx.tick_count, ctx.history, ctx.phase))

    @guard(text="b > 0, вычисление начато")
    def running(self, ctx: EuclidContext) -> bool:
        return ctx.phase is Phase.RUNNING

    @guard(text="b = 0, получен НОД")
    def finished(self, ctx: EuclidContext) -> bool:
        return ctx.phase is Phase.COMPLETED

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=publishing)
    on_tick = transition(source=ready, event=tick, actions=(divide, publish), target=publishing)
    on_reset_ready = transition(source=ready, event=reset, actions=(clear, publish), target=publishing)
    on_reset_completed = transition(source=completed, event=reset, actions=(clear, publish), target=publishing)
    on_ack_running = transition(source=publishing, event=draw_completed, guard=running, target=ready)
    on_ack_finished = transition(source=publishing, event=draw_completed, guard=finished, target=completed)
    on_ack_idle = transition(source=publishing, event=draw_completed, otherwise=True, target=idle)
