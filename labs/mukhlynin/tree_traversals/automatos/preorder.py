"""Controller прямого обхода из отчёта."""

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Node, StartInput, TraversalSnapshot


@dataclass
class PreorderContext(AutomatonContext):
    root: Node | None = None
    p: Node | None = None
    stack: list[Node] = field(default_factory=list)
    latest: int | None = None
    output: list[int] = field(default_factory=list)


class PreorderController(ControllerAutomaton[PreorderContext]):
    start_state = State(initial=True)
    loop = State()
    wait = State()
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
    def draw(self, snapshot: TraversalSnapshot) -> None: ...

    @guard
    def exhausted(self, ctx: PreorderContext) -> bool:
        return ctx.p is None and not ctx.stack

    @guard
    def at_nil(self, ctx: PreorderContext) -> bool:
        return ctx.p is None and bool(ctx.stack)

    @action
    def initialize(self, ctx: PreorderContext, request: StartInput) -> None:
        ctx.root = ctx.p = request.root
        ctx.stack.clear()
        ctx.latest = None
        ctx.output.clear()

    @action
    def go_right(self, ctx: PreorderContext) -> None:
        ctx.p = ctx.stack.pop().right

    @action
    def visit_and_descend(self, ctx: PreorderContext) -> None:
        assert ctx.p is not None
        ctx.latest = ctx.p.key
        ctx.output.append(ctx.p.key)
        ctx.stack.append(ctx.p)
        ctx.p = ctx.p.left

    @action(emit=next_tick)
    def schedule_tick(self, ctx: PreorderContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: PreorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, ctx.p, tuple(ctx.stack), ctx.latest, tuple(ctx.output)))

    @action(emit=draw)
    def publish_final(self, ctx: PreorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, None, (), ctx.latest, tuple(ctx.output), True))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=loop)
    on_finish = transition(source=loop, event=tick, guard=exhausted, actions=(publish_final,), target=finish)
    on_pop = transition(source=loop, event=tick, guard=at_nil, actions=(go_right, publish), target=wait)
    on_push = transition(source=loop, event=tick, otherwise=True, actions=(visit_and_descend, publish), target=wait)
    on_return = transition(source=wait, event=ret_comp, actions=(schedule_tick,), target=loop)
