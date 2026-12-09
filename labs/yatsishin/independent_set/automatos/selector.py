from dataclasses import dataclass

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Search


@dataclass
class Context(AutomatonContext):
    search: Search | None = None
    v: int = 0
    best: int = 0
    u: int = -1


class Selector(ControllerAutomaton[Context]):
    idle = State(initial=True)
    head = State()
    check = State()

    @provided_command
    def select(self, request: Search) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def again(self) -> None: ...

    @required_command
    def selected(self, vertex: int) -> None: ...

    @action
    def begin(self, ctx: Context, request: Search) -> None:
        ctx.search = request
        ctx.v = 0
        ctx.best = len(request.live)
        ctx.u = -1

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action
    def remember(self, ctx: Context) -> None:
        ctx.u = ctx.v
        ctx.best = ctx.search.degrees[ctx.v]

    @action
    def advance(self, ctx: Context) -> None:
        ctx.v += 1

    @action(emit=selected)
    def reply(self, ctx: Context, emit: Emit) -> None:
        emit(ctx.u)

    @guard
    def in_range(self, ctx: Context) -> bool:
        return ctx.v < len(ctx.search.live)

    @guard
    def better(self, ctx: Context) -> bool:
        return ctx.search.live[ctx.v] and ctx.search.degrees[ctx.v] < ctx.best

    start_search = transition(
        source=idle, event=select,
        actions=(begin, schedule,), target=head,
    )

    inspect = transition(
        source=head, event=tick, guard=in_range,
        actions=(schedule,), target=check,
    )

    finish_search = transition(
        source=head, event=tick, otherwise=True,
        actions=(reply,), target=idle,
    )

    save_candidate = transition(
        source=check, event=tick, guard=better,
        actions=(remember, advance, schedule,), target=head,
    )

    skip_candidate = transition(
        source=check, event=tick, otherwise=True,
        actions=(advance, schedule,), target=head,
    )
