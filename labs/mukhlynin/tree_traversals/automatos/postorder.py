"""Controller обратного обхода с указателем q из отчёта."""

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Node, StartInput, TraversalSnapshot


@dataclass
class PostorderContext(AutomatonContext):
    root: Node | None = None
    p: Node | None = None
    q: Node | None = None
    highlighted: Node | None = None
    stack: list[Node] = field(default_factory=list)
    latest: int | None = None
    output: list[int] = field(default_factory=list)


class PostorderController(ControllerAutomaton[PostorderContext]):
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
    def exhausted(self, ctx: PostorderContext) -> bool:
        return ctx.p is None and not ctx.stack

    @guard
    def descending(self, ctx: PostorderContext) -> bool:
        return ctx.p is not None

    @guard
    def has_unvisited_right(self, ctx: PostorderContext) -> bool:
        return (
            ctx.p is None and bool(ctx.stack)
            and ctx.stack[-1].right is not None
            and ctx.stack[-1].right is not ctx.q
        )

    @action
    def initialize(self, ctx: PostorderContext, request: StartInput) -> None:
        ctx.root = ctx.p = request.root
        ctx.q = ctx.highlighted = None
        ctx.stack.clear()
        ctx.latest = None
        ctx.output.clear()

    @action
    def descend_left(self, ctx: PostorderContext) -> None:
        assert ctx.p is not None
        ctx.stack.append(ctx.p)
        ctx.p = ctx.p.left
        ctx.highlighted = ctx.p

    @action
    def go_right(self, ctx: PostorderContext) -> None:
        ctx.p = ctx.stack[-1].right
        ctx.highlighted = ctx.p

    @action
    def visit_top(self, ctx: PostorderContext) -> None:
        ctx.q = ctx.stack.pop()
        ctx.latest = ctx.q.key
        ctx.output.append(ctx.q.key)
        ctx.highlighted = ctx.q

    @action(emit=next_tick)
    def schedule_tick(self, ctx: PostorderContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish(self, ctx: PostorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, ctx.highlighted, tuple(ctx.stack), ctx.latest, tuple(ctx.output)))

    @action(emit=draw)
    def publish_final(self, ctx: PostorderContext, emit: Emit) -> None:
        emit(TraversalSnapshot(ctx.root, None, (), ctx.latest, tuple(ctx.output), True))

    on_start = transition(source=start_state, event=start, actions=(initialize, schedule_tick), target=loop)
    on_finish = transition(source=loop, event=tick, guard=exhausted, actions=(publish_final,), target=finish)
    on_descend = transition(source=loop, event=tick, guard=descending, actions=(descend_left, publish), target=wait)
    on_right = transition(source=loop, event=tick, guard=has_unvisited_right, actions=(go_right, publish), target=wait)
    on_visit = transition(source=loop, event=tick, otherwise=True, actions=(visit_top, publish), target=wait)
    on_return = transition(source=wait, event=ret_comp, actions=(schedule_tick,), target=loop)
