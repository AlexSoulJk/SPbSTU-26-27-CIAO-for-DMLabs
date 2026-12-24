from __future__ import annotations
from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, State, action, guard,
                  provided_command, required_command, transition, Emit)
from ..contracts import StartInput, TreeSnapshot


class Node:
    __slots__ = ("i", "l", "r")

    def __init__(self, i: int) -> None:
        self.i = i
        self.l: Node | None = None
        self.r: Node | None = None


def snapshot_tree(node: Node | None) -> TreeSnapshot:
    if node is None:
        return None
    return (node.i, snapshot_tree(node.l), snapshot_tree(node.r))


def _insert_plain(root: Node | None, key: int) -> Node:
    if root is None:
        return Node(key)
    p = root
    while True:
        if key < p.i:
            if p.l is None:
                p.l = Node(key)
                return root
            p = p.l
        elif key > p.i:
            if p.r is None:
                p.r = Node(key)
                return root
            p = p.r
        else:
            return root


def _build_tree(keys: tuple[int, ...]) -> Node | None:
    root: Node | None = None
    for key in keys:
        root = _insert_plain(root, key)
    return root


@dataclass
class ControllerContext(AutomatonContext):
    T: Node | None = None
    p: Node | None = None
    a: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    start_state = State(initial=True)
    while_state = State()
    wait = State()
    wait_final = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...
    @provided_command
    def tick(self) -> None: ...
    @provided_command
    def ret_comp(self) -> None: ...
    @provided_command
    def reset(self) -> None: ...

    @required_command
    def tick_self(self) -> None: ...
    @required_command
    def draw(self, tree: TreeSnapshot, p: int | None) -> None: ...

    @guard(text="T = nil")
    def is_empty(self, ctx: ControllerContext, request: StartInput) -> bool:
        return not request.keys

    @guard(text="a < p.i and p.l != nil")
    def can_left(self, ctx: ControllerContext) -> bool:
        return ctx.a < ctx.p.i and ctx.p.l is not None

    @guard(text="a > p.i and p.r != nil")
    def can_right(self, ctx: ControllerContext) -> bool:
        return ctx.a > ctx.p.i and ctx.p.r is not None

    @guard(text="a < p.i and p.l = nil")
    def need_left(self, ctx: ControllerContext) -> bool:
        return ctx.a < ctx.p.i and ctx.p.l is None

    @guard(text="a > p.i and p.r = nil")
    def need_right(self, ctx: ControllerContext) -> bool:
        return ctx.a > ctx.p.i and ctx.p.r is None

    @action(emit=draw, text="T := NewNode(a)")
    def make_root(self, ctx: ControllerContext, request: StartInput, emit: Emit) -> None:
        ctx.a = request.a
        ctx.T = Node(request.a)
        ctx.p = None
        emit(snapshot_tree(ctx.T), None)

    @action(emit=tick_self, text="p := T")
    def descend_root(self, ctx: ControllerContext, request: StartInput, emit: Emit) -> None:
        ctx.a = request.a
        ctx.T = _build_tree(request.keys)
        ctx.p = ctx.T
        emit()

    @action(emit=draw, text="p := p.l")
    def step_left(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.p = ctx.p.l
        emit(snapshot_tree(ctx.T), ctx.p.i)

    @action(emit=draw, text="p := p.r")
    def step_right(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.p = ctx.p.r
        emit(snapshot_tree(ctx.T), ctx.p.i)

    @action(emit=draw, text="p.l := NewNode(a)")
    def add_left(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.p.l = Node(ctx.a)
        emit(snapshot_tree(ctx.T), ctx.p.i)

    @action(emit=draw, text="p.r := NewNode(a)")
    def add_right(self, ctx: ControllerContext, emit: Emit) -> None:
        ctx.p.r = Node(ctx.a)
        emit(snapshot_tree(ctx.T), ctx.p.i)

    @action(emit=draw, text="a = p.i, ключ уже в дереве")
    def found(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(snapshot_tree(ctx.T), ctx.p.i)

    @action(emit=tick_self, text="продолжить спуск")
    def resume(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(text="сброс модели")
    def clear(self, ctx: ControllerContext) -> None:
        ctx.T = None
        ctx.p = None
        ctx.a = 0

    on_start_empty = transition(source=start_state, event=start, guard=is_empty,
                                actions=(make_root,), target=wait_final)
    on_start_else = transition(source=start_state, event=start, otherwise=True,
                               actions=(descend_root,), target=while_state)

    on_while_left = transition(source=while_state, event=tick, guard=can_left,
                               actions=(step_left,), target=wait)
    on_while_right = transition(source=while_state, event=tick, guard=can_right,
                                actions=(step_right,), target=wait)
    on_while_add_left = transition(source=while_state, event=tick, guard=need_left,
                                   actions=(add_left,), target=wait_final)
    on_while_add_right = transition(source=while_state, event=tick, guard=need_right,
                                    actions=(add_right,), target=wait_final)
    on_while_found = transition(source=while_state, event=tick, otherwise=True,
                                actions=(found,), target=wait_final)

    on_wait_ack = transition(source=wait, event=ret_comp, actions=(resume,), target=while_state)
    on_final_ack = transition(source=wait_final, event=ret_comp, target=finish)

    on_reset_while = transition(source=while_state, event=reset, actions=(clear,), target=start_state)
    on_reset_wait = transition(source=wait, event=reset, actions=(clear,), target=start_state)
    on_reset_wait_final = transition(source=wait_final, event=reset, actions=(clear,), target=start_state)
    on_reset_finish = transition(source=finish, event=reset, actions=(clear,), target=start_state)