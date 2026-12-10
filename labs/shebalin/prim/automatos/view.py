"""Публикует граф и метки, после чего подтверждает кадр Controller."""

from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext, Emit, Emits, State, ViewAutomaton, action, guard,
    provided_command, required_command, transition,
)

from ..contracts import PrimSnapshot, StartInput


@dataclass
class ViewContext(AutomatonContext):
    snapshot: PrimSnapshot | None = None
    in_flight: bool = False


class View(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    labels = State()

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def advance_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: PrimSnapshot) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def clear(self) -> None: ...

    @required_command(text="tick")
    def emit_tick(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def advance(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def busy(self) -> None: ...

    @required_command(external=True)
    def show_graph(self, snapshot: PrimSnapshot) -> None: ...

    @required_command(external=True)
    def show_labels(self, snapshot: PrimSnapshot) -> None: ...

    @required_command(external=True)
    def clear_window(self) -> None: ...

    @guard
    def can_start(self, ctx: ViewContext) -> bool:
        return not ctx.in_flight and ctx.snapshot is None

    @guard
    def can_advance(self, ctx: ViewContext) -> bool:
        return not ctx.in_flight and ctx.snapshot is not None and not ctx.snapshot.finished

    @guard
    def can_reset(self, ctx: ViewContext) -> bool:
        return not ctx.in_flight and ctx.snapshot is not None

    @action(emits=(busy, start))
    def begin_run(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        ctx.in_flight = True
        emits[self.busy]()
        emits[self.start](request)

    @action(emits=(busy, advance))
    def next_frame(self, ctx: ViewContext, emits: Emits) -> None:
        ctx.in_flight = True
        emits[self.busy]()
        emits[self.advance]()

    @action(emit=reset)
    def forward_reset(self, ctx: ViewContext, emit: Emit) -> None:
        ctx.in_flight = True
        emit()

    @action(text="d := (i, S, T, a, b)")
    def remember(self, ctx: ViewContext, snapshot: PrimSnapshot) -> None:
        ctx.snapshot = snapshot

    @action(emit=show_graph)
    def publish_graph(self, ctx: ViewContext, emit: Emit) -> None:
        assert ctx.snapshot is not None
        emit(ctx.snapshot)

    @action(emit=emit_tick)
    def schedule_tick(self, ctx: ViewContext, emit: Emit) -> None:
        emit()

    @action(emit=show_labels)
    def publish_labels(self, ctx: ViewContext, emit: Emit) -> None:
        assert ctx.snapshot is not None
        emit(ctx.snapshot)

    @action(emit=ret_comp)
    def acknowledge(self, ctx: ViewContext, emit: Emit) -> None:
        ctx.in_flight = False
        emit()

    @action(emit=clear_window)
    def forget(self, ctx: ViewContext, emit: Emit) -> None:
        ctx.snapshot = None
        ctx.in_flight = False
        emit()

    on_start = transition(source=idle, event=start_clicked, guard=can_start, actions=(begin_run,), target=idle)
    on_skip_start = transition(source=idle, event=start_clicked, otherwise=True, target=idle)
    on_advance = transition(source=idle, event=advance_clicked, guard=can_advance, actions=(next_frame,), target=idle)
    on_skip_advance = transition(source=idle, event=advance_clicked, otherwise=True, target=idle)
    on_reset = transition(source=idle, event=reset_clicked, guard=can_reset, actions=(forward_reset,), target=idle)
    on_skip_reset = transition(source=idle, event=reset_clicked, otherwise=True, target=idle)
    on_draw = transition(source=idle, event=draw, actions=(remember, publish_graph, schedule_tick), target=labels)
    on_tick = transition(source=labels, event=tick, actions=(publish_labels, acknowledge), target=idle)
    on_clear = transition(source=idle, event=clear, actions=(forget,), target=idle)
