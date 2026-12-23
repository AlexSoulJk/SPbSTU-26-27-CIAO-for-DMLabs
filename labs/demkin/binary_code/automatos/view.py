from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    Emits,
    State,
    ViewAutomaton,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import Frame, Request


@dataclass
class ViewContext(AutomatonContext):
    frame: Frame | None = None
    auto: bool = False


class View(ViewAutomaton[ViewContext]):
    ready = State(initial=True)
    waiting = State()
    painting = State()
    result_shown = State()
    paused = State()
    finished = State(final=True)

    @provided_command(external=True)
    def begin(self, request: Request) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def continue_clicked(self) -> None: ...

    @provided_command
    def draw(self, frame: Frame) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def start(self, request: Request) -> None: ...

    @required_command
    def advance(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def paint_tick(self) -> None: ...

    @required_command(external=True)
    def render(self, frame: Frame) -> None: ...

    @required_command(external=True)
    def set_controls(self, phase: str) -> None: ...

    @required_command(external=True)
    def show_number(self, frame: Frame) -> None: ...

    @action(emits=(start, set_controls))
    def launch(self, ctx: ViewContext, request: Request, emits: Emits) -> None:
        ctx.auto = request.auto
        emits[self.set_controls]("busy")
        emits[self.start](request)

    @action
    def choose_auto(self, ctx: ViewContext) -> None:
        ctx.auto = True

    @action(emits=(advance, set_controls))
    def one_step(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.set_controls]("busy")
        emits[self.advance]()

    @action(
        emits=(
            show_number,
            paint_tick,
        )
    )
    def prepare(self, ctx: ViewContext, frame: Frame, emits: Emits) -> None:
        ctx.frame = frame
        emits[self.show_number](frame)
        emits[self.paint_tick]()

    @action(emits=(render, paint_tick))
    def show_bits(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](ctx.frame)
        emits[self.paint_tick]()

    @guard
    def last(self, ctx: ViewContext) -> bool:
        return ctx.frame.done

    @guard
    def automatic(self, ctx: ViewContext) -> bool:
        return ctx.auto and not ctx.frame.done

    @action(emits=(ret_comp, set_controls, advance))
    def display(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        if ctx.frame.done:
            emits[self.set_controls]("done")
        elif ctx.auto:
            emits[self.advance]()
        else:
            emits[self.set_controls]("step")

    begin_run = transition(source=ready, event=begin, actions=(launch,), target=waiting)
    run_remaining = transition(
        source=paused,
        event=continue_clicked,
        actions=(choose_auto, one_step),
        target=waiting,
    )
    user_step = transition(
        source=paused, event=next_clicked, actions=(one_step,), target=waiting
    )
    got_frame = transition(
        source=waiting, event=draw, actions=(prepare,), target=painting
    )
    bits = transition(
        source=painting, event=tick, actions=(show_bits,), target=result_shown
    )
    done = transition(
        source=result_shown, event=tick, guard=last, actions=(display,), target=finished
    )
    loop = transition(
        source=result_shown,
        event=tick,
        guard=automatic,
        actions=(display,),
        target=waiting,
    )
    wait_for_user = transition(
        source=result_shown,
        event=tick,
        otherwise=True,
        actions=(display,),
        target=paused,
    )
