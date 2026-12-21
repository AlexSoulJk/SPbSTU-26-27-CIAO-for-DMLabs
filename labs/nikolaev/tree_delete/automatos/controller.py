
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

from ..contracts import StartInput, TreeSnapshot


@dataclass
class Node:
    key: int
    left: Node | None = None
    right: Node | None = None
    parent: Node | None = None


@dataclass
class ControllerContext(AutomatonContext):
    root: Node | None = None
    key: int = 0
    current: Node | None = None
    found: Node | None = None
    phase: str = "idle"
    message: str = "Ожидание запуска"
    finished: bool = False
    ticks: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    search = State()
    wait = State()
    wait_found = State()
    deleting = State()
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

    @required_command(text="draw(tree)")
    def draw(self, snapshot: TreeSnapshot) -> None: ...

    @guard(text="текущий узел найден")
    def key_found(self, ctx: ControllerContext) -> bool:
        return ctx.current is not None and ctx.current.key == ctx.key

    @guard(text="ключ меньше текущего")
    def go_left(self, ctx: ControllerContext) -> bool:
        return ctx.current is not None and ctx.key < ctx.current.key

    @guard(text="ключ больше текущего")
    def go_right(self, ctx: ControllerContext) -> bool:
        return ctx.current is not None and ctx.key > ctx.current.key

    @guard(text="текущий узел отсутствует")
    def not_found(self, ctx: ControllerContext) -> bool:
        return ctx.current is None

    @action(text="построить дерево и начать поиск")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.root = None
        ctx.key = request.key
        ctx.current = None
        ctx.found = None
        ctx.finished = False
        ctx.ticks = 0
        ctx.phase = "start"
        ctx.message = "Исходное дерево построено"

        for value in request.values:
            self._insert(ctx, value)

        ctx.current = ctx.root

    @staticmethod
    def _insert(ctx: ControllerContext, key: int) -> None:
        node = Node(key)

        if ctx.root is None:
            ctx.root = node
            return

        current = ctx.root

        while True:
            if key < current.key:
                if current.left is None:
                    current.left = node
                    node.parent = current
                    return
                current = current.left
            else:
                if current.right is None:
                    current.right = node
                    node.parent = current
                    return
                current = current.right

    @action(text="перейти к левому потомку")
    def move_left(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1
        old = ctx.current.key
        ctx.current = ctx.current.left
        ctx.phase = "search"
        ctx.message = f"{ctx.key} меньше {old}: переходим влево"

    @action(text="перейти к правому потомку")
    def move_right(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1
        old = ctx.current.key
        ctx.current = ctx.current.right
        ctx.phase = "search"
        ctx.message = f"{ctx.key} больше {old}: переходим вправо"

    @action(text="узел найден")
    def mark_found(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1
        ctx.found = ctx.current
        ctx.phase = "found"
        ctx.message = f"Узел {ctx.key} найден"

    @action(text="ключ не найден")
    def mark_missing(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1
        ctx.phase = "not_found"
        ctx.message = f"Узел {ctx.key} не найден"
        ctx.finished = True

    @staticmethod
    def _transplant(
        ctx: ControllerContext,
        old: Node,
        new: Node | None,
    ) -> None:
        if old.parent is None:
            ctx.root = new
        elif old is old.parent.left:
            old.parent.left = new
        else:
            old.parent.right = new

        if new is not None:
            new.parent = old.parent

    @staticmethod
    def _minimum(ctx: ControllerContext, node: Node) -> Node:
        while node.left is not None:
            ctx.ticks += 1
            node = node.left
        return node

    @action(text="удалить найденный узел")
    def delete_node(self, ctx: ControllerContext) -> None:
        node = ctx.found
        ctx.ticks += 1
        if node is None:
            ctx.finished = True
            return

        if node.left is None:
            self._transplant(ctx, node, node.right)

        elif node.right is None:
            self._transplant(ctx, node, node.left)

        else:
            successor = self._minimum(ctx,node.right)

            if successor.parent is not node:
                self._transplant(ctx, successor, successor.right)
                successor.right = node.right
                successor.right.parent = successor

            self._transplant(ctx, node, successor)
            successor.left = node.left
            successor.left.parent = successor

        ctx.current = None
        ctx.found = None
        ctx.phase = "deleted"
        ctx.message = f"Узел {ctx.key} удалён"
        ctx.finished = True

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        nodes = []

        def walk(node: Node | None) -> None:
            if node is None:
                return

            nodes.append((
                node.key,
                node.left.key if node.left else None,
                node.right.key if node.right else None,
                node.parent.key if node.parent else None,
            ))

            walk(node.left)
            walk(node.right)

        walk(ctx.root)

        emit(
            TreeSnapshot(
                nodes=tuple(nodes),
                root=ctx.root.key if ctx.root else None,
                current=(
                    ctx.current.key
                    if ctx.current is not None
                    else ctx.found.key if ctx.found is not None
                    else None
                ),
                phase=ctx.phase,
                message=ctx.message,
                finished=ctx.finished,
                ticks=ctx.ticks,
            )
        )

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    
    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, publish_step),
        target=wait,
    )


    on_search_found = transition(
        source=search,
        event=tick,
        guard=key_found,
        actions=(mark_found, publish_step),
        target=wait_found,
    )

    on_search_left = transition(
        source=search,
        event=tick,
        guard=go_left,
        actions=(move_left, publish_step),
        target=wait,
    )

    on_search_right = transition(
        source=search,
        event=tick,
        guard=go_right,
        actions=(move_right, publish_step),
        target=wait,
    )

    on_search_missing = transition(
        source=search,
        event=tick,
        guard=not_found,
        actions=(mark_missing, publish_step),
        target=finish,
    )
    on_search_otherwise = transition(
        source=search,
        event=tick,
        otherwise=True,
        actions=(mark_missing, publish_step),
        target=finish,
    )
    
    on_wait = transition(
        source=wait,
        event=ret_comp,
        actions=(schedule_tick,),
        target=search,
    )


    on_wait_found = transition(
        source=wait_found,
        event=ret_comp,
        actions=(schedule_tick,),
        target=deleting,
    )

    on_delete = transition(
        source=deleting,
        event=tick,
        actions=(delete_node, publish_step),
        target=finish,
    )
    on_finish_ret_comp = transition(
        source=finish,
        event=ret_comp,
        target=finish,
    )

    on_reset_wait = transition(source=wait, event=reset, target=idle)
    on_reset_found = transition(source=wait_found, event=reset, target=idle)
    on_reset_finish = transition(source=finish, event=reset, target=idle)


__all__ = ["Controller", "ControllerContext"]
