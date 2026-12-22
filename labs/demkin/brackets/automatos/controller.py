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
    text: str = ""
    index: int = 0
    balance: int = 0
    answer: int | None = None
    ticks: int = 0
    done: bool = False


class Controller(ControllerAutomaton[Context]):
    idle = State(initial=True)
    check = State()
    waiting = State()
    finished = State(final=True)
    opening = State()
    closing = State()
    prefix = State()
    end_check = State()

    @provided_command
    def start(self, request: Request) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, frame: Frame) -> None: ...

    @required_command
    def again(self) -> None: ...

    @action
    def initialize(self, ctx: Context, request: Request) -> None:
        ctx.text = request.text

    @action(emit=draw)
    def publish(self, ctx: Context, emit: Emit) -> None:
        emit(Frame(ctx.ticks, ctx.done, ctx.text, ctx.index, ctx.balance, ctx.answer))

    @action
    def count(self, ctx: Context) -> None:
        ctx.ticks += 1

    @guard
    def complete(self, ctx: Context) -> bool:
        return ctx.done

    @action
    def finish(self, ctx: Context) -> None:
        ctx.done = True

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def next_position(self, ctx: Context) -> None:
        ctx.index += 1

    @guard
    def has_symbol(self, ctx: Context) -> bool:
        return ctx.index <= len(ctx.text)

    @guard
    def is_open(self, ctx: Context) -> bool:
        return ctx.text[ctx.index - 1] == "("

    @guard
    def is_close(self, ctx: Context) -> bool:
        return ctx.text[ctx.index - 1] == ")"

    @guard
    def negative(self, ctx: Context) -> bool:
        return ctx.balance < 0

    @action
    def increment(self, ctx: Context) -> None:
        ctx.balance += 1

    @action
    def decrement(self, ctx: Context) -> None:
        ctx.balance -= 1

    @action
    def extra_close(self, ctx: Context) -> None:
        ctx.answer = ctx.index

    @action
    def end_answer(self, ctx: Context) -> None:
        ctx.answer = 0 if ctx.balance == 0 else len(ctx.text) + 1

    read = transition(
        source=check,
        event=tick,
        guard=has_symbol,
        actions=(count, schedule),
        target=opening,
    )
    at_end = transition(
        source=check,
        event=tick,
        otherwise=True,
        actions=(count, schedule),
        target=end_check,
    )
    add = transition(
        source=opening,
        event=tick,
        guard=is_open,
        actions=(count, increment, schedule),
        target=closing,
    )
    skip_open = transition(
        source=opening,
        event=tick,
        otherwise=True,
        actions=(count, schedule),
        target=closing,
    )
    subtract = transition(
        source=closing,
        event=tick,
        guard=is_close,
        actions=(count, decrement, schedule),
        target=prefix,
    )
    skip_close = transition(
        source=closing,
        event=tick,
        otherwise=True,
        actions=(count, schedule),
        target=prefix,
    )
    error = transition(
        source=prefix,
        event=tick,
        guard=negative,
        actions=(count, extra_close, finish, publish),
        target=waiting,
    )
    normal = transition(
        source=prefix,
        event=tick,
        otherwise=True,
        actions=(count, publish),
        target=waiting,
    )
    end = transition(
        source=end_check,
        event=tick,
        actions=(count, end_answer, finish, publish),
        target=waiting,
    )

    begin = transition(
        source=idle, event=start, actions=(initialize, publish), target=waiting
    )
    last_frame = transition(
        source=waiting, event=ret_comp, guard=complete, target=finished
    )
    resume = transition(
        source=waiting,
        event=ret_comp,
        otherwise=True,
        actions=(next_position,),
        target=check,
    )
