from dataclasses import dataclass

from ciao import (
    AutomatonContext, ViewAutomaton, Emit, State, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import Input, Frame


@dataclass
class Context(AutomatonContext):
    frame: Frame | None = None
    automatic: bool = False


class View(ViewAutomaton[Context]):
    idle = State(initial=True)
    waiting = State()
    presenting = State()
    ready = State()
    done = State(final=True)

    @provided_command(external=True)
    def start_clicked(self, request: Input) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def run_all_clicked(self, request: Input) -> None: ...

    @required_command
    def start(self, request: Input) -> None: ...

    @provided_command
    def draw(self, frame: Frame) -> None: ...

    @required_command(external=True)
    def render(self, frame: Frame) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def again(self) -> None: ...

    @action(emit=start)
    def forward(self, ctx: Context, request: Input, emit: Emit) -> None:
        emit(request)

    @action
    def remember(self, ctx: Context, frame: Frame) -> None:
        ctx.frame = frame

    @action
    def enable_automatic(self, ctx: Context) -> None:
        ctx.automatic = True

    @action(emit=again)
    def schedule(self, ctx: Context, emit: Emit) -> None:
        emit()

    @action(emit=render)
    def display(self, ctx: Context, emit: Emit) -> None:
        emit(ctx.frame)

    @action(emit=ret_comp)
    def ack(self, ctx: Context, emit: Emit) -> None:
        emit()

    @guard
    def last(self, ctx: Context) -> bool:
        return ctx.frame.final

    @guard
    def automatic_intermediate_frame(self, ctx: Context, frame: Frame) -> bool:
        return ctx.automatic and not frame.final

    begin = transition(
        source=idle, event=start_clicked,
        actions=(forward,), target=waiting,
    )

    begin_automatic = transition(
        source=idle, event=run_all_clicked,
        actions=(enable_automatic, forward), target=waiting,
    )

    skip_intermediate = transition(
        source=waiting, event=draw, guard=automatic_intermediate_frame,
        actions=(ack,), target=waiting,
    )

    new_frame = transition(
        source=waiting, event=draw, otherwise=True,
        actions=(remember, schedule,), target=presenting,
    )

    display_final = transition(
        source=presenting, event=tick, guard=last,
        actions=(display, ack,), target=done,
    )

    display_step = transition(
        source=presenting, event=tick, otherwise=True,
        actions=(display,), target=ready,
    )

    continue_after_frame = transition(
        source=ready, event=next_clicked,
        actions=(ack,), target=waiting,
    )

    finish_automatically = transition(
        source=ready, event=run_all_clicked,
        actions=(enable_automatic, ack), target=waiting,
    )
