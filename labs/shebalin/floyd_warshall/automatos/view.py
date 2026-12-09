"""Принимает кадр, отображает его и подтверждает завершение отображения."""

from dataclasses import dataclass

from ciao import (
    AutomatonContext, Emit, Emits, State, ViewAutomaton, action, guard, provided_command,
    required_command, transition,
)

from ..contracts import Frame, GraphInput


@dataclass
class DisplayContext(AutomatonContext):
    frame: Frame | None = None


class FloydView(ViewAutomaton[DisplayContext]):
    idle = State(initial=True)
    waiting = State()
    painting = State()
    ready = State()

    @provided_command(external=True)
    def start_clicked(self, graph: GraphInput) -> None: ...

    @provided_command(external=True)
    def step_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, frame: Frame) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @required_command
    def start(self, graph: GraphInput) -> None: ...

    @required_command
    def step(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def schedule_tick(self) -> None: ...

    @required_command(external=True)
    def paint(self, frame: Frame) -> None: ...

    @required_command(external=True)
    def clear(self) -> None: ...

    @required_command(external=True)
    def busy(self) -> None: ...

    @action(emits=(start, busy))
    def send_input(self, ctx: DisplayContext, graph: GraphInput, emits: Emits) -> None:
        emits[self.busy]()
        emits[self.start](graph)

    @action(emits=(step, busy))
    def request_step(self, ctx: DisplayContext, emits: Emits) -> None:
        emits[self.busy]()
        emits[self.step]()

    @action(emits=(reset, clear))
    def clear_frame(self, ctx: DisplayContext, emits: Emits) -> None:
        ctx.frame = None
        emits[self.reset]()
        emits[self.clear]()

    @action(emit=schedule_tick)
    def store(self, ctx: DisplayContext, frame: Frame, emit: Emit) -> None:
        ctx.frame = frame
        emit()

    @action(emits=(paint, ret_comp))
    def display(self, ctx: DisplayContext, emits: Emits) -> None:
        assert ctx.frame is not None
        emits[self.paint](ctx.frame)
        emits[self.ret_comp]()

    @guard
    def has_next_frame(self, ctx: DisplayContext) -> bool:
        return ctx.frame is not None and not ctx.frame.phase.terminal

    begin = transition(source=idle, event=start_clicked, actions=(send_input,), target=waiting)
    accept = transition(source=waiting, event=draw, actions=(store,), target=painting)
    show = transition(source=painting, event=tick, actions=(display,), target=ready)
    next_frame = transition(source=ready, event=step_clicked, guard=has_next_frame,
                            actions=(request_step,), target=waiting)
    no_next_frame = transition(source=ready, event=step_clicked, otherwise=True, target=ready)
    rewind = transition(source=ready, event=reset_clicked, actions=(clear_frame,), target=idle)

    # В FIFO могут попасть два нажатия до того, как окно обработает команду busy.
    repeated_start = transition(source=waiting, event=start_clicked, target=waiting)
    repeated_step = transition(source=waiting, event=step_clicked, target=waiting)
    early_reset = transition(source=waiting, event=reset_clicked, target=waiting)
    repeated_reset = transition(source=idle, event=reset_clicked, target=idle)
