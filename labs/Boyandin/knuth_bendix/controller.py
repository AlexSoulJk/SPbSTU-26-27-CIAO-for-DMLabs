from __future__ import annotations

from dataclasses import dataclass

from ciao import (AutomatonContext, ControllerAutomaton, Emit, State,
                  action, guard, provided_command, required_command, transition)


@dataclass(frozen=True)
class StartInput:
    s1: str = ""
    s2: str = ""
    rules: tuple = ()




class Phase:
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"


class RewriteRule:
    def __init__(self, lhs: str, rhs: str):
        self.lhs = lhs
        self.rhs = rhs

    def find(self, text: str) -> int:
        return text.find(self.lhs)


@dataclass(frozen=True)
class Snapshot:
    s1: str = ""
    s2: str = ""
    trace: tuple = ()
    phase: str = Phase.IDLE


@dataclass
class Context(AutomatonContext):
    s1: str = ""
    s2: str = ""
    rules: tuple = ()
    trace: tuple = ()
    phase: str = Phase.IDLE


class KnuthBendixController(ControllerAutomaton[Context]):
    idle = State(initial=True)
    ready = State()
    checking = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def request_step(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @action(emit=continue_run)
    def schedule_check(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        ctx.s1 = ctx.initial_s1 = request.s1
        ctx.s2 = ctx.initial_s2 = request.s2
        ctx.rules = request.rules
        ctx.trace = ()
        ctx.phase = Phase.RUNNING

    @action(text="применить первое подходящее правило к любой позиции строк")
    def apply_rule(self, ctx: Context) -> None:
        if not ctx.s1 or not ctx.s2:
            ctx.phase = Phase.COMPLETED
            return
        for rule in ctx.rules:
            idx = ctx.s1.find(rule.lhs)
            if idx != -1:
                ctx.trace += (rule.lhs + " -> " + rule.rhs,)
                ctx.s1 = ctx.s1[:idx] + rule.rhs + ctx.s1[idx + len(rule.lhs):]
                return
            idx = ctx.s2.find(rule.lhs)
            if idx != -1:
                ctx.trace += (rule.lhs + " -> " + rule.rhs,)
                ctx.s2 = ctx.s2[:idx] + rule.rhs + ctx.s2[idx + len(rule.lhs):]
                return
        if ctx.s1 == ctx.s2:
            ctx.phase = Phase.COMPLETED

    @action
    def mark_completed(self, ctx: Context) -> None:
        ctx.phase = Phase.COMPLETED

    @action
    def clear(self, ctx: Context) -> None:
        ctx.s1 = ctx.s2 = ""
        ctx.trace = ()
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Snapshot(ctx.s1, ctx.s2, ctx.trace, ctx.phase))

    @guard(text="сравнение не завершено")
    def running(self, ctx: Context) -> bool:
        return ctx.phase is Phase.RUNNING

    @guard(text="b = 0, получен НОД")
    def finished(self, ctx: Context) -> bool:
        return ctx.phase is Phase.COMPLETED

    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=publishing)
    on_step = transition(source=ready, event=request_step, actions=(schedule_check,), target=checking)
    on_tick = transition(source=checking, event=tick, guard=running,
                         actions=(apply_rule, publish), target=publishing)
    on_final_tick = transition(source=checking, event=tick, otherwise=True,
                               actions=(mark_completed, publish), target=publishing)
    on_reset_ready = transition(source=ready, event=reset, actions=(clear, publish), target=publishing)
    on_reset_completed = transition(source=completed, event=reset, actions=(clear, publish), target=publishing)
    on_ack_running = transition(source=publishing, event=draw_completed, guard=running, target=ready)
    on_ack_finished = transition(source=publishing, event=draw_completed, guard=finished, target=completed)
    on_ack_idle = transition(source=publishing, event=draw_completed, otherwise=True, target=idle)
