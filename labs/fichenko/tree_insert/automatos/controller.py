

from __future__ import annotations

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

from ..contracts import StartInput, Tree, TreeSnapshot


@dataclass(slots=True)
class Node:
    """Узел N: поле ключа i и ссылки l, r."""

    key: int
    left: Node | None = None
    right: Node | None = None


def _thaw(tree: Tree) -> Node | None:
    if tree is None:
        return None
    key, left, right = tree
    return Node(key, _thaw(left), _thaw(right))


def _freeze(node: Node | None) -> Tree:
    if node is None:
        return None
    return (node.key, _freeze(node.left), _freeze(node.right))


@dataclass
class ControllerContext(AutomatonContext):
    """Переменные отчёта: T: ↑N, p: ↑N, a: key."""

    T: Node | None = None
    p: Node | None = None
    a: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    """Спускается от корня и вешает новый узел на пустую ссылку."""

    idle = State(initial=True)
    loop = State()
    wait = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command(text="draw(T, p)")
    def draw(self, snapshot: TreeSnapshot) -> None: ...

    @guard(text="T = nil")
    def tree_empty(self, ctx: ControllerContext, request: StartInput) -> bool:
        return request.tree is None

    @guard(text="a < p.i and p.l != nil")
    def go_left(self, ctx: ControllerContext) -> bool:
        return ctx.a < ctx.p.key and ctx.p.left is not None

    @guard(text="a > p.i and p.r != nil")
    def go_right(self, ctx: ControllerContext) -> bool:
        return ctx.a > ctx.p.key and ctx.p.right is not None

    @guard(text="a < p.i and p.l = nil")
    def add_left(self, ctx: ControllerContext) -> bool:
        return ctx.a < ctx.p.key and ctx.p.left is None

    @guard(text="a > p.i and p.r = nil")
    def add_right(self, ctx: ControllerContext) -> bool:
        return ctx.a > ctx.p.key and ctx.p.right is None

    @action(text="T := NewNode(a)")
    def init_empty(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.a = request.key
        ctx.T = Node(request.key)
        ctx.p = None

    @action(text="p := T")
    def init_tree(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.a = request.key
        ctx.T = _thaw(request.tree)
        ctx.p = ctx.T

    @action(text="p := p.l")
    def descend_left(self, ctx: ControllerContext) -> None:
        ctx.p = ctx.p.left

    @action(text="p := p.r")
    def descend_right(self, ctx: ControllerContext) -> None:
        ctx.p = ctx.p.right

    @action(text="p.l := NewNode(a)")
    def new_left(self, ctx: ControllerContext) -> None:
        ctx.p.left = Node(ctx.a)

    @action(text="p.r := NewNode(a)")
    def new_right(self, ctx: ControllerContext) -> None:
        ctx.p.right = Node(ctx.a)

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(emit=draw)
    def publish_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            TreeSnapshot(
                _freeze(ctx.T), ctx.p.key if ctx.p is not None else None
            )
        )

    on_start_empty = transition(
        source=idle,
        event=start,
        guard=tree_empty,
        actions=(init_empty, publish_draw),
        target=finish,
    )
    on_start_tree = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(init_tree, schedule_tick),
        target=loop,
    )
    on_loop_left = transition(
        source=loop,
        event=tick,
        guard=go_left,
        actions=(descend_left, publish_draw),
        target=wait,
    )
    on_loop_right = transition(
        source=loop,
        event=tick,
        guard=go_right,
        actions=(descend_right, publish_draw),
        target=wait,
    )
    on_loop_new_left = transition(
        source=loop,
        event=tick,
        guard=add_left,
        actions=(new_left, publish_draw),
        target=finish,
    )
    on_loop_new_right = transition(
        source=loop,
        event=tick,
        guard=add_right,
        actions=(new_right, publish_draw),
        target=finish,
    )
    on_loop_found = transition(
        source=loop,
        event=tick,
        otherwise=True,
        actions=(publish_draw,),
        target=finish,
    )
    on_wait = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=loop,
    )
    on_reset_wait = transition(source=wait, event=reset, target=idle)
    on_reset_finished = transition(source=finish, event=reset, target=idle)


__all__ = ["Controller", "ControllerContext", "Node"]
