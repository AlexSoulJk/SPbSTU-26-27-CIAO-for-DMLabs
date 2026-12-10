from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, State, Emit,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame
from ..model import update_cell


@dataclass
class Context(AutomatonContext):
    T: list[list[int]] = field(default_factory=list)
    n: int = 0
    i: int = 0
    j: int = 0
    k: int = 0
    ticks: int = 0
    checks: int = 0
    cell: tuple[int, int, int] | None = None
    changed: bool = False
    message: str = ""
    finished: bool = False


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    for_i = State()
    for_j = State()
    for_k = State()
    wait_initial = State()
    wait_cell = State()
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
    def more_i(self, ctx: Context) -> bool:
        return ctx.i < ctx.n

    @guard
    def more_j(self, ctx: Context) -> bool:
        return ctx.j < ctx.n

    @guard
    def more_k(self, ctx: Context) -> bool:
        return ctx.k < ctx.n

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        ctx.T = [list(row) for row in request.matrix]
        ctx.n = len(ctx.T)
        ctx.i = ctx.j = ctx.k = ctx.ticks = ctx.checks = 0
        ctx.cell = None
        ctx.changed = ctx.finished = False
        ctx.message = "T := R. Исходное отношение."

    @action
    def count(self, ctx: Context) -> None:
        ctx.ticks += 1

    @action
    def begin_j(self, ctx: Context) -> None:
        ctx.j = 0

    @action
    def begin_k(self, ctx: Context) -> None:
        ctx.k = 0

    @action
    def advance_i(self, ctx: Context) -> None:
        ctx.i += 1

    @action
    def advance_j(self, ctx: Context) -> None:
        ctx.j += 1

    @action
    def advance_k(self, ctx: Context) -> None:
        ctx.k += 1

    @action
    def check_cell(self, ctx: Context) -> None:
        i, j, k = ctx.i, ctx.j, ctx.k
        a, b, old = ctx.T[j][i], ctx.T[i][k], ctx.T[j][k]
        ctx.changed = update_cell(ctx.T, i, j, k)
        ctx.cell = (i, j, k)
        ctx.checks += 1
        ctx.message = (f"T[{j+1},{k+1}] = {old} ∨ ({a} ∧ {b}) = {ctx.T[j][k]}"
                       + (" — добавлена связь" if ctx.changed else " — без изменений"))

    @action
    def finish(self, ctx: Context) -> None:
        ctx.finished = True
        ctx.cell = None
        ctx.changed = False
        ctx.message = "Транзитивное замыкание построено."

    @action(emit=next_tick)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(tuple(tuple(r) for r in ctx.T), ctx.cell, ctx.changed,
                   ctx.ticks, ctx.checks, ctx.message, ctx.finished))

    init = transition(source=idle, event=start, actions=(initialize, publish), target=wait_initial)
    restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait_initial)
    reset_initial = transition(source=wait_initial, event=start, actions=(initialize, publish), target=wait_initial)
    reset_cell = transition(source=wait_cell, event=start, actions=(initialize, publish), target=wait_initial)
    begin = transition(source=wait_initial, event=ret_comp, actions=(schedule,), target=for_i)
    outer = transition(source=for_i, event=tick, guard=more_i, actions=(count, begin_j, schedule), target=for_j)
    end = transition(source=for_i, event=tick, otherwise=True, actions=(count, finish, publish), target=completed)
    middle = transition(source=for_j, event=tick, guard=more_j, actions=(count, begin_k, schedule), target=for_k)
    middle_end = transition(source=for_j, event=tick, otherwise=True, actions=(count, advance_i, schedule), target=for_i)
    inner = transition(source=for_k, event=tick, guard=more_k, actions=(count, check_cell, publish), target=wait_cell)
    inner_end = transition(source=for_k, event=tick, otherwise=True, actions=(count, advance_j, schedule), target=for_j)
    resume = transition(source=wait_cell, event=ret_comp, actions=(advance_k, schedule), target=for_k)
