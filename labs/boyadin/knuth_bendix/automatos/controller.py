from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
                  provided_command, required_command, transition)

from ..contracts import ComparisonResult, MAX_LENGTH, Phase, RewriteRule, Snapshot, StartInput


def parse_input(s1: str, s2: str, rules_str: str) -> StartInput:
    def to_rule(s: str) -> RewriteRule:
        lhs, rhs = (p.strip() for p in s.split('->'))
        if not lhs or not rhs:
            raise ValueError(f'Неверное правило: {s!r}')
        return RewriteRule(lhs, rhs)
    if not isinstance(s1, str) or not isinstance(s2, str):
        raise ValueError('Строки должны быть строками')
    s1, s2 = s1.strip(), s2.strip()
    if len(s1) > MAX_LENGTH or len(s2) > MAX_LENGTH:
        raise ValueError(f'Длина строк не должна превышать {MAX_LENGTH}')
    rules = tuple(to_rule(r) for r in (rules_str.split(',') if rules_str.strip() else []))
    return StartInput(s1, s2, rules)


@dataclass
class Context(AutomatonContext):
    initial_s1: str = ""
    initial_s2: str = ""
    s1: str = ""
    s2: str = ""
    rules: tuple = ()
    trace: tuple = ()
    tick_count: int = 0
    result: str = Phase.IDLE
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
        ctx.initial_s1 = ctx.s1 = request.s1
        ctx.initial_s2 = ctx.s2 = request.s2
        ctx.rules = request.rules
        ctx.trace = ()
        ctx.tick_count = 0
        ctx.result = ComparisonResult.IN_PROGRESS
        ctx.phase = Phase.RUNNING

    @action(text='применить первое подходящее правило к любой позиции строк')
    def apply_rule(self, ctx: Context) -> None:
        ctx.tick_count += 1
        if not ctx.s1 or not ctx.s2:
            ctx.result = ComparisonResult.NOT_EQUAL if ctx.s1 != ctx.s2 else ComparisonResult.EQUAL
            ctx.phase = Phase.COMPLETED
            return
        for rule in ctx.rules:
            idx = ctx.s1.find(rule.lhs)
            if idx != -1:
                ctx.trace += (rule.lhs + ' -> ' + rule.rhs,)
                ctx.s1 = ctx.s1[:idx] + rule.rhs + ctx.s1[idx + len(rule.lhs):]
                ctx.result = ComparisonResult.IN_PROGRESS
                return
            idx = ctx.s2.find(rule.lhs)
            if idx != -1:
                ctx.trace += (rule.lhs + ' -> ' + rule.rhs,)
                ctx.s2 = ctx.s2[:idx] + rule.rhs + ctx.s2[idx + len(rule.lhs):]
                ctx.result = ComparisonResult.IN_PROGRESS
                return
        ctx.result = ComparisonResult.EQUAL if ctx.s1 == ctx.s2 else ComparisonResult.NOT_EQUAL
        ctx.phase = Phase.COMPLETED

    @action
    def mark_completed(self, ctx: Context) -> None:
        ctx.phase = Phase.COMPLETED

    @action
    def clear(self, ctx: Context) -> None:
        ctx.initial_s1 = ctx.initial_s2 = ctx.s1 = ctx.s2 = ''
        ctx.rules = ()
        ctx.trace = ()
        ctx.tick_count = 0
        ctx.result = ComparisonResult.IN_PROGRESS
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Snapshot(ctx.s1, ctx.s2, ctx.trace, ctx.result, ctx.tick_count, ctx.phase))

    @guard(text='сравнение не завершено')
    def running(self, ctx: Context) -> bool:
        return ctx.phase is Phase.RUNNING

    @guard(text='сравнение завершено')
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
