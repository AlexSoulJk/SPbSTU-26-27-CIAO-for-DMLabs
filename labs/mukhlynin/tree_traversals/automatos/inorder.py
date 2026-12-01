"""Controller симметричного обхода из отчёта."""

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Node, StartInput, TraversalSnapshot


@dataclass
class InorderContext(AutomatonContext):
    root: Node | None = None
    p: Node | None = None
    stack: list[Node] = field(default_factory=list)
    latest: int | None = None
    output: list[int] = field(default_factory=list)


class InorderController(ControllerAutomaton[InorderContext]):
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
    def exhausted(self, ctx: InorderContext) -> bool:
        return ctx.p is None and not ctx.stack

    @guard
    def at_nil(self, ctx: InorderContext) -> bool:
        return ctx.p is None and bool(ctx.stack)

    @action
    def initialize(self, ctx: InorderContext, request: StartInput) -> None:
        ctx.root = ctx.p = request.root
        ctx.stack.clear()
        ctx.latest = None
        ctx.output.clear()

    @action
    def visit_from_stack(self, ctx: InorderContext) -> None:
        node = ctx.stack.pop()
        ctx.latest = node.key
        ctx.output.append(node.key)
        ctx.p = node.right

    @action
    def descend_left(self, ctx: InorderContext) -> None:
        assert ctx.p is not None
        ctx.stack.append(ctx.p)
        ctx.p = ctx.p.left

    @action(emit=next_tick)
    def schedule_tick(self, ctx: InorderContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: InorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, ctx.p, tuple(ctx.stack), ctx.latest, tuple(ctx.output)))

    @action(emit=draw)
    def publish_final(self, ctx: InorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, None, (), ctx.latest, tuple(ctx.output), True))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=loop)
    on_finish = transition(source=loop, event=tick, guard=exhausted, actions=(publish_final,), target=finish)
    on_pop = transition(source=loop, event=tick, guard=at_nil, actions=(visit_from_stack, publish), target=wait)
    on_push = transition(source=loop, event=tick, otherwise=True, actions=(descend_left, publish), target=wait)
    on_return = transition(source=wait, event=ret_comp, actions=(schedule_tick,), target=loop)
