"""Пошаговый автомат Квайна по состояниям round/pairs/cover из отчёта."""
from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, State, Emit,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame
from ..model import can_glue, glue, covers, cost, subset


@dataclass
class Context(AutomatonContext):
    n: int = 0
    M: tuple[str, ...] = ()
    A: list[str] = field(default_factory=list)
    B: list[str] = field(default_factory=list)
    U: set[str] = field(default_factory=set)
    P: list[str] = field(default_factory=list)
    i: int = 0
    j: int = 1
    s: int = 0
    best: tuple[str, ...] = ()
    b: int = 0
    ticks: int = 0
    rounds: int = 0
    pairs: int = 0
    pair: tuple[int, int] | None = None
    mask: int | None = None
    candidate: tuple[str, ...] = ()
    message: str = ""
    finished: bool = False


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    round = State()
    pairs_state = State()
    cover = State()
    wait_initial = State()
    wait_pair = State()
    wait_round = State()
    wait_cover = State()
    completed = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @guard
    def has_round(self, ctx: Context) -> bool:
        return bool(ctx.A)

    @guard
    def has_pair(self, ctx: Context) -> bool:
        return ctx.i < len(ctx.A) - 1

    @guard
    def has_subset(self, ctx: Context) -> bool:
        return ctx.s < (1 << len(ctx.P))

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        ctx.n, ctx.M = request.n, request.minterms
        ctx.A, ctx.B, ctx.P = list(ctx.M), [], []
        ctx.U = set()
        ctx.i, ctx.j, ctx.s = 0, 1, 0
        ctx.best, ctx.b = (), 0
        ctx.ticks = ctx.rounds = ctx.pairs = 0
        ctx.pair, ctx.mask, ctx.candidate = None, None, ()
        ctx.finished = False
        ctx.message = "Исходные минтермы. A := M, P := ∅"

    @action
    def begin_round(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.rounds += 1
        ctx.B, ctx.U, ctx.i, ctx.j = [], set(), 0, 1
        ctx.pair, ctx.mask = None, None
        ctx.message = f"Раунд {ctx.rounds}: сравниваем все пары из A"

    @action
    def inspect_pair(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.pairs += 1
        ctx.pair = ctx.i, ctx.j
        a, b = ctx.A[ctx.i], ctx.A[ctx.j]
        if can_glue(a, b):
            merged = glue(a, b)
            if merged not in ctx.B:
                ctx.B.append(merged)
            ctx.U.update((a, b))
            ctx.message = f"{a} + {b} → {merged}: склеивание"
        else:
            ctx.message = f"{a} и {b}: склеивание невозможно"

    @action
    def advance_pair(self, ctx: Context) -> None:
        if ctx.j < len(ctx.A) - 1:
            ctx.j += 1
        else:
            ctx.i += 1
            ctx.j = ctx.i + 1

    @action
    def collect(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.pair = None
        new = [x for x in ctx.A if x not in ctx.U]
        ctx.P.extend(x for x in new if x not in ctx.P)
        ctx.message = f"Раунд завершён. Новые простые импликанты: {', '.join(new) or 'нет'}"

    @action
    def next_round(self, ctx: Context) -> None:
        ctx.A = list(ctx.B)

    @action
    def prepare_cover(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.s = 0
        ctx.best = ()
        ctx.b = ctx.n * len(ctx.P) + 1
        ctx.message = f"Получено {len(ctx.P)} простых импликант. Ищем покрытие."

    @action
    def inspect_subset(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.mask = ctx.s
        ctx.candidate = subset(tuple(ctx.P), ctx.s)
        candidate_cost = cost(ctx.candidate)
        valid = covers(ctx.candidate, ctx.M)
        if valid and candidate_cost < ctx.b:
            ctx.best, ctx.b = ctx.candidate, candidate_cost
            ctx.message = f"Покрытие №{ctx.s}: новое лучшее, стоимость {ctx.b}"
        else:
            ctx.message = (f"Покрытие №{ctx.s}: " +
                           (f"стоимость {candidate_cost}, лучшее {ctx.b}" if valid
                            else "не покрывает все минтермы"))

    @action
    def advance_subset(self, ctx: Context) -> None:
        ctx.s += 1

    @action
    def finish(self, ctx: Context) -> None:
        ctx.ticks += 1
        ctx.finished = True
        ctx.mask = None
        ctx.message = f"Минимальная ДНФ найдена. Стоимость: {ctx.b}"

    @action(emit=next_tick)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.n, ctx.M, tuple(ctx.A), tuple(ctx.B),
                   tuple(x for x in ctx.A if x in ctx.U), tuple(ctx.P),
                   ctx.pair, ctx.mask, ctx.candidate, ctx.best,
                   ctx.b if ctx.P or ctx.finished else None,
                   ctx.ticks, ctx.rounds, ctx.pairs, ctx.message, ctx.finished))

    init = transition(source=idle, event=start, actions=(initialize, publish), target=wait_initial)
    restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait_initial)
    reset_initial = transition(source=wait_initial, event=start, actions=(initialize, publish), target=wait_initial)
    reset_pair = transition(source=wait_pair, event=start, actions=(initialize, publish), target=wait_initial)
    reset_round = transition(source=wait_round, event=start, actions=(initialize, publish), target=wait_initial)
    reset_cover = transition(source=wait_cover, event=start, actions=(initialize, publish), target=wait_initial)
    begin = transition(source=wait_initial, event=ret_comp, actions=(schedule,), target=round)
    round_step = transition(source=round, event=tick, guard=has_round,
                            actions=(begin_round, schedule), target=pairs_state)
    round_end = transition(source=round, event=tick, otherwise=True,
                           actions=(prepare_cover, schedule), target=cover)
    pair_step = transition(source=pairs_state, event=tick, guard=has_pair,
                           actions=(inspect_pair, publish), target=wait_pair)
    pair_end = transition(source=pairs_state, event=tick, otherwise=True,
                          actions=(collect, publish), target=wait_round)
    resume_pair = transition(source=wait_pair, event=ret_comp,
                             actions=(advance_pair, schedule), target=pairs_state)
    resume_round = transition(source=wait_round, event=ret_comp,
                              actions=(next_round, schedule), target=round)
    cover_step = transition(source=cover, event=tick, guard=has_subset,
                            actions=(inspect_subset, publish), target=wait_cover)
    cover_end = transition(source=cover, event=tick, otherwise=True,
                           actions=(finish, publish), target=completed)
    resume_cover = transition(source=wait_cover, event=ret_comp,
                              actions=(advance_subset, schedule), target=cover)
