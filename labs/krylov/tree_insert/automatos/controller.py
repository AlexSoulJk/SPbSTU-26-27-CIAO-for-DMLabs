from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, State, Emit, action, guard,
                  provided_command, required_command, transition)
from ..contracts import Frame, Input, Insertion


@dataclass
class Work(AutomatonContext):
    task: Insertion | None = None


class TreeController(ControllerAutomaton[Work]):
    ready = State(initial=True)
    descending = State()

    @provided_command
    def load(self, entry: Input) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def output(self, frame: Frame) -> None: ...

    @action
    def install(self, ctx: Work, entry: Input) -> None:
        ctx.task = entry.task

    @guard
    def vacant(self, ctx: Work) -> bool:
        tree = ctx.task
        return tree.path not in tree.nodes

    @guard
    def same_key(self, ctx: Work) -> bool:
        tree = ctx.task
        return tree.nodes.get(tree.path) == tree.key

    @guard
    def smaller(self, ctx: Work) -> bool:
        tree = ctx.task
        return tree.path in tree.nodes and tree.key < tree.nodes[tree.path]

    @action(emit=output)
    def root(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.picture('Начинаем поиск места от корня.'))

    @action(emit=output)
    def left(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.descend('L'))

    @action(emit=output)
    def right(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.descend('R'))

    @action(emit=output)
    def attach(self, ctx: Work, emit: Emit) -> None:
        tree = ctx.task
        tree.nodes[tree.path] = tree.key
        emit(tree.picture(f'Вставлен узел {tree.key}.', True))

    @action(emit=output)
    def found(self, ctx: Work, emit: Emit) -> None:
        emit(ctx.task.picture(f'Ключ {ctx.task.key} уже есть в дереве.', True))

    linked = State()
    located = State()
    begin = transition(source=ready, event=load, actions=(install, root), target=descending)
    next_insert = transition(source=linked, event=load, actions=(install, root), target=descending)
    next_search = transition(source=located, event=load, actions=(install, root), target=descending)
    insert = transition(source=descending, event=tick, guard=vacant, actions=(attach,), target=linked)
    match = transition(source=descending, event=tick, guard=same_key, actions=(found,), target=located)
    branch_left = transition(source=descending, event=tick, guard=smaller, actions=(left,), target=descending)
    branch_right = transition(source=descending, event=tick, otherwise=True, actions=(right,), target=descending)
