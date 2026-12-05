"""Автомат Controller алгоритма Решето Эратосфена."""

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

from ..contracts import SieveSnapshot, StartInput


@dataclass
class SieveContext(AutomatonContext):
    limit: int = 0
    candidates: set[int] = field(default_factory=set)
    primes: list[int] = field(default_factory=list)
    x: int = 0
    y: int = 0
    crossed_now: list[int] = field(default_factory=list)


class SieveController(ControllerAutomaton[SieveContext]):
    start_state = State(initial=True)
    init = State()
    check_outer = State()
    calc_x = State()
    wait = State()
    check_inner = State()
    calc_y = State()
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
    def draw(self, snapshot: SieveSnapshot) -> None: ...

    @guard
    def has_candidates(self, ctx: SieveContext) -> bool:
        return bool(ctx.candidates)

    @guard
    def has_multiple(self, ctx: SieveContext) -> bool:
        return ctx.y <= ctx.limit

    @action
    def initialize(self, ctx: SieveContext, request: StartInput) -> None:
        ctx.limit = request.limit
        ctx.candidates = set()
        ctx.primes = []
        ctx.x = 0
        ctx.y = 0
        ctx.crossed_now = []

    @action
    def fill_candidates(self, ctx: SieveContext) -> None:
        ctx.candidates = set(range(2, ctx.limit + 1))

    @action
    def select_prime(self, ctx: SieveContext) -> None:
        ctx.x = min(ctx.candidates)
        ctx.candidates.remove(ctx.x)
        ctx.primes.append(ctx.x)
        ctx.y = ctx.x * ctx.x
        ctx.crossed_now = []

    @action
    def cross_multiple(self, ctx: SieveContext) -> None:
        if ctx.y in ctx.candidates:
            ctx.candidates.remove(ctx.y)
            ctx.crossed_now.append(ctx.y)
        ctx.y += ctx.x

    @action(emit=next_tick)
    def schedule_tick(self, ctx: SieveContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_step(self, ctx: SieveContext, emit: Emit) -> None:
        emit(
            SieveSnapshot(
                limit=ctx.limit,
                current_prime=ctx.x,
                primes=tuple(ctx.primes),
                candidates=frozenset(ctx.candidates),
                crossed_now=tuple(ctx.crossed_now),
                finished=False,
            )
        )

    @action(emit=draw)
    def publish_final(self, ctx: SieveContext, emit: Emit) -> None:
        emit(
            SieveSnapshot(
                limit=ctx.limit,
                current_prime=None,
                primes=tuple(ctx.primes),
                candidates=frozenset(ctx.candidates),
                crossed_now=(),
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
        actions=(fill_candidates, schedule_tick),
        target=check_outer,
    )
    outer_continue = transition(
        source=check_outer,
        event=tick,
        guard=has_candidates,
        actions=(select_prime, schedule_tick),
        target=calc_x,
    )
    outer_done = transition(
        source=check_outer,
        event=tick,
        otherwise=True,
        actions=(publish_final,),
        target=finish,
    )
    show_prime = transition(
        source=calc_x,
        event=tick,
        actions=(publish_step,),
        target=wait,
    )
    after_draw = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=check_inner,
    )
    inner_continue = transition(
        source=check_inner,
        event=tick,
        guard=has_multiple,
        actions=(cross_multiple, schedule_tick),
        target=calc_y,
    )
    inner_done = transition(
        source=check_inner,
        event=tick,
        otherwise=True,
        actions=(schedule_tick,),
        target=check_outer,
    )
    inner_step = transition(
        source=calc_y,
        event=tick,
        actions=(schedule_tick,),
        target=check_inner,
    )
