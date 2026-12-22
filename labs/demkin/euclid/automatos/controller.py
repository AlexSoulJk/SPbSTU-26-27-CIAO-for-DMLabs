from dataclasses import dataclass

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

from ..contracts import Frame, Request


@dataclass
class Context(AutomatonContext):
    a: int = 0
    b: int = 0
    previous: tuple[int, int] | None = None
    ticks: int = 0
    done: bool = False


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    check = State()
    waiting = State()
    finished = State(final=True)

    @provided_command
    def start(self, request: Request) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @action
    def initialize(self, ctx: Context, request: Request) -> None:
        ctx.a, ctx.b = request.a, request.b

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.ticks, ctx.done, ctx.a, ctx.b, ctx.previous))

    @action
    def count(self, ctx: Context) -> None:
        ctx.ticks += 1

    @guard
    def complete(self, ctx: Context) -> bool:
        return ctx.done

    @action
    def finish(self, ctx: Context) -> None:
        ctx.done = True

    @guard
    def has_more(self, ctx: Context) -> bool:
        return ctx.b > 0

    @action
    def divide(self, ctx: Context) -> None:
        ctx.previous = (ctx.a, ctx.b)
        ctx.a, ctx.b = ctx.b, ctx.a % ctx.b

    step = transition(
        source=check,
        event=tick,
        guard=has_more,
        actions=(count, divide, publish),
        target=waiting,
    )
    end = transition(
        source=check,
        event=tick,
        otherwise=True,
        actions=(count, finish, publish),
        target=waiting,
    )

    begin = transition(
        source=idle, event=start, actions=(initialize, publish), target=waiting
    )
    last_frame = transition(
        source=waiting, event=ret_comp, guard=complete, target=finished
    )
    resume = transition(source=waiting, event=ret_comp, otherwise=True, target=check)
