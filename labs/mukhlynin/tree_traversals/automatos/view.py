"""View маршрутизирует выбранный обход и публикует снимки для Window."""

from dataclasses import dataclass

from ciao import (
    AutomatonContext, Emits, State, ViewAutomaton, action, provided_command,
    required_command, transition,
)

from ..contracts import ControlsPresentation, StartInput, StatusPresentation, TraversalMode, TraversalSnapshot


@dataclass
class ViewContext(AutomatonContext):
    mode: TraversalMode | None = None
    output: tuple[int, ...] = ()
    can_continue: bool = False


class TraversalView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command
    def start_inorder(self, request: StartInput) -> None: ...

    @required_command
    def start_preorder(self, request: StartInput) -> None: ...

    @required_command
    def start_postorder(self, request: StartInput) -> None: ...

    @required_command
    def resume_inorder(self) -> None: ...

    @required_command
    def resume_preorder(self) -> None: ...

    @required_command
    def resume_postorder(self) -> None: ...

    @required_command(external=True)
    def render_tree(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_stack(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_output(self, snapshot: TraversalSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @action(emits=(start_inorder, start_preorder, start_postorder, render_controls))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.mode = request.mode
        ctx.output = ()
        ctx.can_continue = False
        emits[self.render_controls](ControlsPresentation(False, False))
        operation = {
            TraversalMode.INORDER: self.start_inorder,
            TraversalMode.PREORDER: self.start_preorder,
            TraversalMode.POSTORDER: self.start_postorder,
        }[request.mode]
        emits[operation](request)

    @action
    def remember(self, ctx: ViewContext, snapshot: TraversalSnapshot) -> None:
        ctx.output = snapshot.output
        ctx.can_continue = not snapshot.finished

    @action(emits=(render_tree, render_stack, render_output, render_controls, render_status))
    def show(self, ctx: ViewContext, snapshot: TraversalSnapshot, emits: Emits) -> None:
        emits[self.render_tree](snapshot)
        emits[self.render_stack](snapshot)
        emits[self.render_output](snapshot)
        emits[self.render_controls](ControlsPresentation(False, ctx.can_continue))
        status = "Обход завершён" if snapshot.finished else "Можно выполнить следующий шаг"
        emits[self.render_status](StatusPresentation(status))

    @action(emits=(resume_inorder, resume_preorder, resume_postorder, render_controls))
    def resume(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.can_continue = False
        emits[self.render_controls](ControlsPresentation(False, False))
        operation = {
            TraversalMode.INORDER: self.resume_inorder,
            TraversalMode.PREORDER: self.resume_preorder,
            TraversalMode.POSTORDER: self.resume_postorder,
        }[ctx.mode]
        emits[operation]()

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    on_draw = transition(source=pending, event=draw, actions=(remember, show), target=ready)
    on_next = transition(source=ready, event=next_clicked, actions=(resume,), target=pending)
