from dataclasses import dataclass
from ciao import (AutomatonContext, ViewAutomaton, State, Emit, Emits,
                  action, guard, provided_command, required_command, transition)
from ..contracts import StartInput, Frame


@dataclass
class ViewContext(AutomatonContext):
    frame: Frame | None = None


class View(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, frame: Frame) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def render(self, frame: Frame) -> None: ...

    @required_command(external=True)
    def busy(self) -> None: ...

    @action(emits=(busy, start))
    def launch(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.busy]()
        emits[self.start](request)

    @action(emits=(busy, ret_comp))
    def proceed(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.busy]()
        emits[self.ret_comp]()

    @guard
    def finished(self, ctx: ViewContext, frame: Frame) -> bool:
        return frame.finished

    @action(emit=render)
    def present(self, ctx: ViewContext, frame: Frame, emit: Emit) -> None:
        ctx.frame = frame
        emit(frame)

    init = transition(source=idle, event=start_clicked, actions=(launch,), target=pending)
    restart = transition(source=completed, event=start_clicked, actions=(launch,), target=pending)
    reset_running = transition(source=ready, event=start_clicked, actions=(launch,), target=pending)
    next_step = transition(source=ready, event=next_clicked, actions=(proceed,), target=pending)
    final_frame = transition(source=pending, event=draw, guard=finished, actions=(present,), target=completed)
    next_frame = transition(source=pending, event=draw, otherwise=True, actions=(present,), target=ready)
    ignore_double_start = transition(source=pending, event=start_clicked, target=pending)
    ignore_double_next = transition(source=pending, event=next_clicked, target=pending)
    ignore_final_next = transition(source=completed, event=next_clicked, target=completed)
