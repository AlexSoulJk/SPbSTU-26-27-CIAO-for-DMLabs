from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, State, Emit,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame
from ..model import Traversal


@dataclass
class Context(AutomatonContext):
    model: Traversal = field(default_factory=Traversal)
    ticks: int = 0
    finished: bool = False


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    loop = State()
    wait = State()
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
    def exhausted(self, ctx: Context) -> bool:
        return ctx.model.done()

    @guard
    def descending(self, ctx: Context) -> bool:
        return ctx.model.p is not None

    @guard
    def right_pending(self, ctx: Context) -> bool:
        return ctx.model.needs_right()

    @action
    def initialize(self, ctx: Context, request: StartInput) -> None:
        ctx.model = Traversal.begin(request.nodes, request.mode)
        ctx.ticks = 0
        ctx.finished = False

    @action
    def count(self, ctx: Context) -> None:
        ctx.ticks += 1

    @action
    def push(self, ctx: Context) -> None:
        ctx.model.push()

    @action
    def right(self, ctx: Context) -> None:
        ctx.model.go_right()

    @action
    def pop(self, ctx: Context) -> None:
        ctx.model.pop()

    @action
    def finish(self, ctx: Context) -> None:
        ctx.finished = True
        ctx.model.active = None
        ctx.model.message = "Обход завершён"

    @action(emit=next_tick)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        m = ctx.model
        emit(Frame(m.nodes, m.mode, m.p, m.q, tuple(m.stack), tuple(m.visited),
                   m.active, ctx.ticks, m.message, ctx.finished))

    init = transition(source=idle, event=start, actions=(initialize, publish), target=wait)
    restart = transition(source=completed, event=start, actions=(initialize, publish), target=wait)
    reset = transition(source=wait, event=start, actions=(initialize, publish), target=wait)
    resume = transition(source=wait, event=ret_comp, actions=(schedule,), target=loop)
    end = transition(source=loop, event=tick, guard=exhausted, actions=(count, finish, publish), target=completed)
    down = transition(source=loop, event=tick, guard=descending, actions=(count, push, publish), target=wait)
    visit_right = transition(source=loop, event=tick, guard=right_pending, actions=(count, right, publish), target=wait)
    up = transition(source=loop, event=tick, otherwise=True, actions=(count, pop, publish), target=wait)
