from __future__ import annotations
from dataclasses import dataclass
from ciao import (AutomatonContext, ViewAutomaton, State, action,
                  provided_command, required_command, transition, Emits)
from ..contracts import (ControlsPresentation, DataPresentation,
                         StatusPresentation, TreeSnapshot, WAITING_CONTROLS)


@dataclass
class ViewContext(AutomatonContext):
    tree: TreeSnapshot = None
    prev: TreeSnapshot = None
    p: int | None = None


class View(ViewAutomaton[ViewContext]):
    wait = State(initial=True)
    drawing = State()

    @provided_command
    def draw(self, tree: TreeSnapshot, p: int | None) -> None: ...

    @provided_command(external=True)
    def frame_presented(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...
    @required_command(external=True)
    def render_data(self, data: DataPresentation) -> None: ...
    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...
    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @action(emits=(render_data, render_controls), text="draw_tree")
    def show_tree(self, ctx: ViewContext, tree: TreeSnapshot, p: int | None, emits: Emits) -> None:
        ctx.prev = ctx.tree
        ctx.tree = tree
        ctx.p = p
        emits[self.render_data](DataPresentation(tree=tree, highlight=None, message=""))
        emits[self.render_controls](WAITING_CONTROLS)

    @action(emits=(render_data, render_status, ret_comp), text="highlight_node")
    def highlight_and_ack(self, ctx: ViewContext, emits: Emits) -> None:
        highlight = ctx.p if ctx.p is not None else (ctx.tree[0] if ctx.tree else None)
        if ctx.prev is None and ctx.tree is not None:
            status = f"Создан корень с ключом {ctx.tree[0]}"
        elif ctx.tree != ctx.prev:
            status = f"Вставлен новый узел; подсвечен родитель {ctx.p}"
        else:
            status = f"Узел {ctx.p}: сравнение ключей"
        emits[self.render_data](DataPresentation(tree=ctx.tree, highlight=highlight, message=""))
        emits[self.render_status](StatusPresentation(status))
        emits[self.ret_comp]()

    @action(text="очистка кадра")
    def clear(self, ctx: ViewContext) -> None:
        ctx.tree = None
        ctx.prev = None
        ctx.p = None

    on_draw = transition(source=wait, event=draw, actions=(show_tree,), target=drawing)
    on_presented = transition(source=drawing, event=frame_presented,
                              actions=(highlight_and_ack,), target=wait)
    on_reset = transition(source=drawing, event=reset, actions=(clear,), target=wait)