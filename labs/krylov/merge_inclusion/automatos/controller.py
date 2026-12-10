from dataclasses import dataclass

from ciao import (AutomatonContext, ControllerAutomaton, State, Emit, action,
                  guard, provided_command, required_command, transition)
from ..contracts import Input, Frame, Step


@dataclass
class SearchContext(AutomatonContext):
    a: tuple[int, ...] = ()
    b: tuple[int, ...] = ()
    pa: int = 0
    pb: int = 0


class InclusionController(ControllerAutomaton[SearchContext]):
    ready = State(initial=True)
    scan = State()
    compare = State()
    wait = State()
    finish = State()

    @provided_command
    def start(self, entry: Input) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @action
    def initialize(self, ctx: SearchContext, entry: Input) -> None:
        ctx.a, ctx.b = entry.task
        ctx.pa = ctx.pb = 0

    @action(emit=next_tick)
    def schedule(self, ctx: SearchContext, emit: Emit) -> None:
        emit()

    @guard
    def can_compare(self, ctx: SearchContext) -> bool:
        return ctx.pa < len(ctx.a) and ctx.pb < len(ctx.b)

    @guard
    def missing(self, ctx: SearchContext) -> bool:
        return ctx.a[ctx.pa] < ctx.b[ctx.pb]

    @guard
    def skip_b(self, ctx: SearchContext) -> bool:
        return ctx.a[ctx.pa] > ctx.b[ctx.pb]

    @action(emit=draw)
    def skip(self, ctx: SearchContext, emit: Emit) -> None:
        value = ctx.b[ctx.pb]
        ctx.pb += 1
        emit(Frame(ctx.a, ctx.b, ctx.pa, ctx.pb, Step.SKIP,
                   f'{value} пропускаем в B.'))

    @action(emit=draw)
    def match(self, ctx: SearchContext, emit: Emit) -> None:
        value = ctx.a[ctx.pa]
        ctx.pa += 1
        ctx.pb += 1
        emit(Frame(ctx.a, ctx.b, ctx.pa, ctx.pb, Step.MATCH,
                   f'{value} найден в обоих множествах.'))

    @action(emit=draw)
    def miss(self, ctx: SearchContext, emit: Emit) -> None:
        emit(Frame(ctx.a, ctx.b, ctx.pa, ctx.pb, Step.MISS,
                   f'{ctx.a[ctx.pa]} отсутствует в B.', False))

    @action(emit=draw)
    def end(self, ctx: SearchContext, emit: Emit) -> None:
        included = ctx.pa == len(ctx.a)
        note = 'Все элементы A найдены.' if included else 'Список B закончился раньше A.'
        emit(Frame(ctx.a, ctx.b, ctx.pa, ctx.pb, Step.END, note, included))

    begin = transition(source=ready, event=start, actions=(initialize, schedule), target=scan)
    restart = transition(source=finish, event=start, actions=(initialize, schedule), target=scan)
    check = transition(source=scan, event=tick, guard=can_compare, actions=(schedule,), target=compare)
    exhausted = transition(source=scan, event=tick, otherwise=True, actions=(end,), target=finish)
    absent = transition(source=compare, event=tick, guard=missing, actions=(miss,), target=finish)
    advance_b = transition(source=compare, event=tick, guard=skip_b, actions=(skip,), target=wait)
    advance_both = transition(source=compare, event=tick, otherwise=True, actions=(match,), target=wait)
    resume = transition(source=wait, event=ret_comp, actions=(schedule,), target=scan)
