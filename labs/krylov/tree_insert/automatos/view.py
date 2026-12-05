from dataclasses import dataclass

from ciao import (AutomatonContext, ViewAutomaton, State, Emit, action, guard,
                  provided_command, required_command, transition)
from ..contracts import Frame, Input


@dataclass
class Screen(AutomatonContext):
    latest: Frame | None = None
    automatic: bool = False


class Display(ViewAutomaton[Screen]):
    idle = State(initial=True)
    computing = State()
    paused = State()

    @provided_command(external=True)
    def start(self, entry: Input) -> None: ...

    @provided_command(external=True)
    def step(self) -> None: ...

    @provided_command
    def accept(self, frame: Frame) -> None: ...

    @required_command
    def submit(self, entry: Input) -> None: ...

    @required_command
    def resume(self) -> None: ...

    @required_command(external=True)
    def paint(self, frame: Frame) -> None: ...

    @action(emit=submit)
    def begin(self, ctx: Screen, entry: Input, emit: Emit) -> None:
        ctx.automatic = entry.automatic
        emit(entry)

    @action(emit=resume)
    def advance(self, ctx: Screen, emit: Emit) -> None:
        emit()

    @action(emit=paint)
    def publish(self, ctx: Screen, frame: Frame, emit: Emit) -> None:
        ctx.latest = frame
        emit(frame)

    @guard
    def finished(self, ctx: Screen, frame: Frame) -> bool:
        return frame.done

    @guard
    def play(self, ctx: Screen, frame: Frame) -> bool:
        return ctx.automatic and not frame.done

    load = transition(source=idle, event=start, actions=(begin,), target=computing)
    finish = transition(source=computing, event=accept, guard=finished, actions=(publish,), target=idle)
    autoplay = transition(source=computing, event=accept, guard=play, actions=(publish, advance), target=computing)
    wait_for_user = transition(source=computing, event=accept, otherwise=True, actions=(publish,), target=paused)
    next_step = transition(source=paused, event=step, actions=(advance,), target=computing)
