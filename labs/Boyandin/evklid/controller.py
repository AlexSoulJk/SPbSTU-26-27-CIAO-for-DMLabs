from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from ciao import AutomatonContext, ControllerAutomaton, Emit, State, action, guard, provided_command, required_command, transition

@dataclass(frozen=True)
class StartInput:
    a: int
    b: int
MAX_INPUT = 1000000000

def parse_input(a: str, b: str) -> StartInput:

    def to_int(s: str) -> int:
        try:
            return int(s.strip())
        except ValueError as exc:
            raise ValueError(f'Неверный ввод: {s!r}') from exc
    if not isinstance(a, str) or not isinstance(b, str):
        raise ValueError('Входные данные должны быть строками')
    a_val = to_int(a)
    b_val = to_int(b)
    if a_val <= 0 or b_val <= 0:
        raise ValueError(f'Числа должны быть положительными: a={a_val}, b={b_val}')
    if a_val > MAX_INPUT or b_val > MAX_INPUT:
        raise ValueError(f'Числа слишком большие: {MAX_INPUT} максимум')
    return StartInput(a_val, b_val)

class Iteration:

    def __init__(self, number, first, second, quotient, remainder):
        self.number = number
        self.first = first
        self.second = second
        self.quotient = quotient
        self.remainder = remainder

@dataclass(frozen=True)
class Snapshot:
    initial_a: int
    initial_b: int
    a: int
    b: int
    tick_count: int
    history: tuple
    phase: str
MAX_INPUT = 1000000000

def parse_input(a: str, b: str) -> StartInput:

    def to_int(s: str) -> int:
        try:
            return int(s.strip())
        except ValueError as exc:
            raise ValueError(f'Неверный ввод: {s!r}') from exc
    if not isinstance(a, str) or not isinstance(b, str):
        raise ValueError('Входные данные должны быть строками')
    a_val = to_int(a)
    b_val = to_int(b)
    if a_val <= 0 or b_val <= 0:
        raise ValueError(f'Числа должны быть положительными: a={a_val}, b={b_val}')
    if a_val > MAX_INPUT or b_val > MAX_INPUT:
        raise ValueError(f'Числа слишком большие: {MAX_INPUT} максимум')
    return StartInput(a_val, b_val)

class Phase:
    IDLE = 'idle'
    RUNNING = 'running'
    COMPLETED = 'completed'

@dataclass
class EuclidContext(AutomatonContext):
    initial_a: int = 0
    initial_b: int = 0
    a: int = 0
    b: int = 0
    tick_count: int = 0
    history: tuple = ()
    phase: str = Phase.IDLE

class EuclidController(ControllerAutomaton[EuclidContext]):
    idle = State(initial=True)
    ready = State()
    checking = State()
    publishing = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None:
        ...

    @provided_command
    def request_step(self) -> None:
        ...

    @provided_command
    def tick(self) -> None:
        ...

    @provided_command
    def reset(self) -> None:
        ...

    @provided_command
    def draw_completed(self) -> None:
        ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None:
        ...

    @required_command
    def continue_run(self) -> None:
        ...

    @action(emit=continue_run)
    def schedule_check(self, ctx: EuclidContext, emit: Emit) -> None:
        emit()

    @action
    def initialize(self, ctx: EuclidContext, request: StartInput) -> None:
        ctx.initial_a = ctx.a = request.a
        ctx.initial_b = ctx.b = request.b
        ctx.tick_count = 0
        ctx.history = ()
        ctx.phase = Phase.RUNNING

    @action
    def count_tick(self, ctx: EuclidContext) -> None:
        ctx.tick_count += 1

    @action(text='q, r := divmod(a, b); a := b; b := r')
    def divide(self, ctx: EuclidContext) -> None:
        q, r = divmod(ctx.a, ctx.b)
        ctx.history += (Iteration(len(ctx.history) + 1, ctx.a, ctx.b, q, r),)
        ctx.a, ctx.b = (ctx.b, r)

    @action
    def mark_completed(self, ctx: EuclidContext) -> None:
        ctx.phase = Phase.COMPLETED

    @action
    def clear(self, ctx: EuclidContext) -> None:
        ctx.initial_a = ctx.initial_b = ctx.a = ctx.b = ctx.tick_count = 0
        ctx.history = ()
        ctx.phase = Phase.IDLE

    @action(emit=draw)
    def publish(self, ctx: EuclidContext, emit: Emit) -> None:
        emit(Snapshot(ctx.initial_a, ctx.initial_b, ctx.a, ctx.b, ctx.tick_count, ctx.history, ctx.phase))

    @guard(text='b > 0')
    def has_divisor(self, ctx: EuclidContext) -> bool:
        return ctx.b > 0

    @guard(text='вычисление начато, b > 0')
    def running(self, ctx: EuclidContext) -> bool:
        return ctx.phase is Phase.RUNNING and ctx.b > 0

    @guard(text='последний остаток равен нулю')
    def needs_final_check(self, ctx: EuclidContext) -> bool:
        return ctx.phase is Phase.RUNNING and ctx.b == 0

    @guard(text='b = 0, получен НОД')
    def finished(self, ctx: EuclidContext) -> bool:
        return ctx.phase is Phase.COMPLETED
    on_start = transition(source=idle, event=start, actions=(initialize, publish), target=publishing)
    on_step = transition(source=ready, event=request_step, actions=(schedule_check,), target=checking)
    on_tick = transition(source=checking, event=tick, guard=has_divisor, actions=(count_tick, divide, publish), target=publishing)
    on_final_tick = transition(source=checking, event=tick, otherwise=True, actions=(count_tick, mark_completed, publish), target=publishing)
    on_reset_ready = transition(source=ready, event=reset, actions=(clear, publish), target=publishing)
    on_reset_completed = transition(source=completed, event=reset, actions=(clear, publish), target=publishing)
    on_ack_zero = transition(source=publishing, event=draw_completed, guard=needs_final_check, actions=(schedule_check,), target=checking)
    on_ack_running = transition(source=publishing, event=draw_completed, guard=running, target=ready)
    on_ack_finished = transition(source=publishing, event=draw_completed, guard=finished, target=completed)
    on_ack_idle = transition(source=publishing, event=draw_completed, otherwise=True, target=idle)