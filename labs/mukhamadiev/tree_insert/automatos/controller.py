"""Controller: пошаговый поиск свободного места и вставка ключа в дерево."""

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

from ..contracts import StartRequest, Tree, TreeFrame
from ..tree import attach_child, node_at


@dataclass(slots=True)
class ControllerContext(AutomatonContext):
    """Рабочие данные алгоритма и исходное дерево для команды сброса."""

    tree: Tree = None
    initial_tree: Tree = None
    key: int = 0
    initial_key: int = 0
    current_path: str | None = None
    visited_paths: tuple[str, ...] = ()
    new_path: str | None = None
    comparisons: int = 0
    message: str = ""
    done: bool = False
    error: bool = False


class TreeController(ControllerAutomaton[ControllerContext]):
    """Выполняет одно сравнение за одну команду tick."""

    ready = State(initial=True)
    searching = State()
    completed = State()

    @provided_command
    def start(self, request: StartRequest) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command(text="показать снимок дерева")
    def send_frame(self, frame: TreeFrame) -> None: ...

    @guard(text="T = nil")
    def empty_tree(self, ctx: ControllerContext, request: StartRequest) -> bool:
        return request.tree is None

    @guard(text="a = p.i")
    def equal_key(self, ctx: ControllerContext) -> bool:
        node = node_at(ctx.tree, ctx.current_path or "")
        return node is not None and ctx.key == node.key

    @guard(text="a < p.i and p.l != nil")
    def descend_left_guard(self, ctx: ControllerContext) -> bool:
        node = node_at(ctx.tree, ctx.current_path or "")
        return node is not None and ctx.key < node.key and node.left is not None

    @guard(text="a < p.i and p.l = nil")
    def insert_left_guard(self, ctx: ControllerContext) -> bool:
        node = node_at(ctx.tree, ctx.current_path or "")
        return node is not None and ctx.key < node.key and node.left is None

    @guard(text="a > p.i and p.r != nil")
    def descend_right_guard(self, ctx: ControllerContext) -> bool:
        node = node_at(ctx.tree, ctx.current_path or "")
        return node is not None and ctx.key > node.key and node.right is not None

    @guard(text="a > p.i and p.r = nil")
    def insert_right_guard(self, ctx: ControllerContext) -> bool:
        node = node_at(ctx.tree, ctx.current_path or "")
        return node is not None and ctx.key > node.key and node.right is None

    @action(text="Создать корень с ключом a")
    def create_root(self, ctx: ControllerContext, request: StartRequest) -> None:
        from ..contracts import TreeNode

        ctx.initial_tree = request.tree
        ctx.initial_key = request.key
        ctx.tree = TreeNode(request.key)
        ctx.key = request.key
        ctx.current_path = ""
        ctx.visited_paths = ("",)
        ctx.new_path = ""
        ctx.comparisons = 0
        ctx.message = f"Дерево было пустым: ключ {request.key} стал корнем."
        ctx.done = True
        ctx.error = False

    @action(text="Подготовить поиск от корня")
    def begin_search(self, ctx: ControllerContext, request: StartRequest) -> None:
        ctx.initial_tree = request.tree
        ctx.initial_key = request.key
        ctx.tree = request.tree
        ctx.key = request.key
        ctx.current_path = ""
        ctx.visited_paths = ("",)
        ctx.new_path = None
        ctx.comparisons = 0
        assert request.tree is not None
        ctx.message = f"Начинаем поиск с корня {request.tree.key}."
        ctx.done = False
        ctx.error = False

    @action(text="Сместить указатель p к левому потомку")
    def descend_left(self, ctx: ControllerContext) -> None:
        node = node_at(ctx.tree, ctx.current_path or "")
        assert node is not None
        ctx.comparisons += 1
        ctx.current_path = (ctx.current_path or "") + "L"
        ctx.visited_paths += (ctx.current_path,)
        ctx.new_path = None
        ctx.message = f"{ctx.key} < {node.key}: переходим к левому потомку."

    @action(text="Сместить указатель p к правому потомку")
    def descend_right(self, ctx: ControllerContext) -> None:
        node = node_at(ctx.tree, ctx.current_path or "")
        assert node is not None
        ctx.comparisons += 1
        ctx.current_path = (ctx.current_path or "") + "R"
        ctx.visited_paths += (ctx.current_path,)
        ctx.new_path = None
        ctx.message = f"{ctx.key} > {node.key}: переходим к правому потомку."

    @action(text="Создать новый левый узел")
    def attach_left(self, ctx: ControllerContext) -> None:
        parent_path = ctx.current_path or ""
        parent = node_at(ctx.tree, parent_path)
        assert parent is not None
        ctx.comparisons += 1
        ctx.tree = attach_child(ctx.tree, parent_path, "L", ctx.key)
        ctx.current_path = parent_path + "L"
        ctx.visited_paths += (ctx.current_path,)
        ctx.new_path = ctx.current_path
        ctx.message = f"{ctx.key} < {parent.key}: слева свободно - ключ вставлен."
        ctx.done = True

    @action(text="Создать новый правый узел")
    def attach_right(self, ctx: ControllerContext) -> None:
        parent_path = ctx.current_path or ""
        parent = node_at(ctx.tree, parent_path)
        assert parent is not None
        ctx.comparisons += 1
        ctx.tree = attach_child(ctx.tree, parent_path, "R", ctx.key)
        ctx.current_path = parent_path + "R"
        ctx.visited_paths += (ctx.current_path,)
        ctx.new_path = ctx.current_path
        ctx.message = f"{ctx.key} > {parent.key}: справа свободно - ключ вставлен."
        ctx.done = True

    @action(text="Оставить дерево без изменений: ключ уже найден")
    def keep_existing(self, ctx: ControllerContext) -> None:
        node = node_at(ctx.tree, ctx.current_path or "")
        assert node is not None
        ctx.comparisons += 1
        ctx.new_path = None
        ctx.message = f"{ctx.key} = {node.key}: такой ключ уже есть, дерево не изменилось."
        ctx.done = True

    @action(text="Восстановить исходное дерево")
    def restore_initial_tree(self, ctx: ControllerContext) -> None:
        ctx.tree = ctx.initial_tree
        ctx.key = ctx.initial_key
        ctx.current_path = None
        ctx.visited_paths = ()
        ctx.new_path = None
        ctx.comparisons = 0
        ctx.message = "Сброс выполнен. Можно изменить параметры и начать заново."
        ctx.done = False
        ctx.error = False

    @action(text="Сообщить о некорректной позиции поиска")
    def report_unexpected_state(self, ctx: ControllerContext) -> None:
        ctx.message = "Не удалось определить текущий узел дерева. Запустите алгоритм заново."
        ctx.done = True
        ctx.error = True

    @action(emit=send_frame)
    def publish_frame(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            TreeFrame(
                tree=ctx.tree,
                key=ctx.key,
                current_path=ctx.current_path,
                visited_paths=ctx.visited_paths,
                new_path=ctx.new_path,
                comparisons=ctx.comparisons,
                message=ctx.message,
                done=ctx.done,
                error=ctx.error,
            )
        )

    # Запуск: пустое дерево сразу получает корень.
    on_ready_empty = transition(
        source=ready,
        event=start,
        guard=empty_tree,
        actions=(create_root, publish_frame),
        target=completed,
    )
    on_ready_nonempty = transition(
        source=ready,
        event=start,
        otherwise=True,
        actions=(begin_search, publish_frame),
        target=searching,
    )

    on_ready_reset = transition(
        source=ready,
        event=reset,
        actions=(restore_initial_tree, publish_frame),
        target=ready,
    )
    on_searching_reset = transition(
        source=searching,
        event=reset,
        actions=(restore_initial_tree, publish_frame),
        target=ready,
    )
    on_completed_reset = transition(
        source=completed,
        event=reset,
        actions=(restore_initial_tree, publish_frame),
        target=ready,
    )

    # Один tick обрабатывает текущий узел.
    on_tick_equal = transition(
        source=searching,
        event=tick,
        guard=equal_key,
        actions=(keep_existing, publish_frame),
        target=completed,
    )
    on_tick_left = transition(
        source=searching,
        event=tick,
        guard=descend_left_guard,
        actions=(descend_left, publish_frame),
        target=searching,
    )
    on_tick_insert_left = transition(
        source=searching,
        event=tick,
        guard=insert_left_guard,
        actions=(attach_left, publish_frame),
        target=completed,
    )
    on_tick_right = transition(
        source=searching,
        event=tick,
        guard=descend_right_guard,
        actions=(descend_right, publish_frame),
        target=searching,
    )
    on_tick_insert_right = transition(
        source=searching,
        event=tick,
        guard=insert_right_guard,
        actions=(attach_right, publish_frame),
        target=completed,
    )
    on_tick_unexpected = transition(
        source=searching,
        event=tick,
        otherwise=True,
        actions=(report_unexpected_state, publish_frame),
        target=completed,
    )


__all__ = ["ControllerContext", "TreeController"]
