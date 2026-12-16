from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Input, Frame


@dataclass
class Context(AutomatonContext):
    prefs: Input | None = None
    bride: list[int] = field(default_factory=list)
    groom: list[int] = field(default_factory=list)
    p: list[int] = field(default_factory=list)
    r: list[int] = field(default_factory=list)
    k: int = 0
    i: int = 0
    m: int = -1
    w: int = -1
    status: str = ''


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    init = State()
    wait = State()
    loop = State()
    scan = State()
    free = State()
    compare = State()
    wait_end = State()
    done = State(final=True)

    @provided_command
    def start(self, request: Input) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def again(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @action
    def begin(self, ctx: Context, request: Input) -> None:
        ctx.prefs = request
        ctx.i = ctx.k = 0
        ctx.status = 'Все участники свободны.'

    @action
    def init_one(self, ctx: Context) -> None:
        ctx.bride.append(-1)
        ctx.groom.append(-1)
        ctx.p.append(0)
        ctx.r.append(0)
        ctx.i += 1

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def rewind(self, ctx: Context) -> None:
        ctx.m = 0

    @action
    def advance(self, ctx: Context) -> None:
        ctx.m += 1

    @action
    def propose(self, ctx: Context) -> None:
        ctx.w = ctx.prefs.order[ctx.m][ctx.p[ctx.m]]
        ctx.p[ctx.m] += 1

    @action
    def accept_free(self, ctx: Context) -> None:
        ctx.k += 1
        ctx.status = f'{ctx.prefs.men[ctx.m]} → {ctx.prefs.women[ctx.w]}: предложение принято.'

    @action
    def replace_partner(self, ctx: Context) -> None:
        old = ctx.groom[ctx.w]
        ctx.bride[old] = -1
        ctx.status = f'{ctx.prefs.men[ctx.m]} → {ctx.prefs.women[ctx.w]}: смена пары. {ctx.prefs.men[old]} теперь свободен.'

    @action
    def pair(self, ctx: Context) -> None:
        ctx.bride[ctx.m] = ctx.w
        ctx.groom[ctx.w] = ctx.m
        ctx.r[ctx.w] = ctx.prefs.ranks[ctx.w][ctx.m]

    @action
    def reject(self, ctx: Context) -> None:
        ctx.status = f'{ctx.prefs.men[ctx.m]} → {ctx.prefs.women[ctx.w]}: отказ. Текущая пара сохраняется.'

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.prefs, tuple(ctx.bride), tuple(ctx.p), ctx.m, ctx.w, ctx.status, False))

    @action(emit=draw)
    def finish_frame(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.prefs, tuple(ctx.bride), tuple(ctx.p), -1, -1, 'Получено устойчивое паросочетание.', True))

    @guard
    def more_rows(self, ctx: Context) -> bool:
        return ctx.i < len(ctx.prefs.men)

    @guard
    def unfinished(self, ctx: Context) -> bool:
        return ctx.k < len(ctx.bride)

    @guard
    def available(self, ctx: Context) -> bool:
        return ctx.bride[ctx.m] == -1

    @guard
    def unpaired(self, ctx: Context) -> bool:
        return ctx.groom[ctx.w] == -1

    @guard
    def preferred(self, ctx: Context) -> bool:
        return ctx.prefs.ranks[ctx.w][ctx.m] > ctx.r[ctx.w]

    start_model = transition(
        source=idle, event=start,
        actions=(begin, schedule,), target=init,
    )

    initialize_row = transition(
        source=init, event=tick, guard=more_rows,
        actions=(init_one, schedule,), target=init,
    )

    initialized = transition(
        source=init, event=tick, otherwise=True,
        actions=(publish,), target=wait,
    )

    next_round = transition(
        source=wait, event=ret_comp,
        actions=(schedule,), target=loop,
    )

    search_free = transition(
        source=loop, event=tick, guard=unfinished,
        actions=(rewind, schedule,), target=scan,
    )

    completed = transition(
        source=loop, event=tick, otherwise=True,
        actions=(finish_frame,), target=wait_end,
    )

    found = transition(
        source=scan, event=tick, guard=available,
        actions=(propose, schedule,), target=free,
    )

    keep_searching = transition(
        source=scan, event=tick, otherwise=True,
        actions=(advance, schedule,), target=scan,
    )

    first_partner = transition(
        source=free, event=tick, guard=unpaired,
        actions=(accept_free, pair, publish,), target=wait,
    )

    check_rating = transition(
        source=free, event=tick, otherwise=True,
        actions=(schedule,), target=compare,
    )

    change = transition(
        source=compare, event=tick, guard=preferred,
        actions=(replace_partner, pair, publish,), target=wait,
    )

    decline = transition(
        source=compare, event=tick, otherwise=True,
        actions=(reject, publish,), target=wait,
    )

    finish = transition(
        source=wait_end, event=ret_comp,
        target=done,
    )
