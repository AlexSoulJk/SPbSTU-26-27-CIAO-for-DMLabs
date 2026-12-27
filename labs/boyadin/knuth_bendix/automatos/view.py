from __future__ import annotations

from dataclasses import dataclass

from ciao import (AutomatonContext, Emits, State, ViewAutomaton, action, guard,
                  provided_command, required_command, transition)

from ..contracts import Phase, Snapshot, StartInput


@dataclass(frozen=True)
class Presentation:
    s1: str = ""
    s2: str = ""
    trace: tuple = ()
    result: str = "in_progress"
    tick_count: int = 0
    phase: str = Phase.IDLE
    busy: bool = False

    @property
    def can_step(self):
        return self.phase in (Phase.RUNNING, Phase.IDLE) and (not self.busy)

    @property
    def can_start(self):
        return self.phase is Phase.IDLE

    @property
    def can_reset(self):
        return self.phase in (Phase.RUNNING, Phase.COMPLETED)


@dataclass
class ViewContext(AutomatonContext):
    s1: str = ""
    s2: str = ""
    trace: tuple = ()
    result: str = "in_progress"
    tick_count: int = 0
    phase: str = Phase.IDLE


class KnuthBendixView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    pending = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def request_step(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def draw_completed(self) -> None: ...

    @required_command(external=True)
    def render(self, presentation: Presentation) -> None: ...

    @action(emits=(render, start))
    def forward_start(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.s1, ctx.s2, ctx.trace, ctx.result, ctx.tick_count, ctx.phase, busy=True))
        emits[self.start](request)

    @action(emits=(render, request_step))
    def forward_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.s1, ctx.s2, ctx.trace, ctx.result, ctx.tick_count, ctx.phase, busy=True))
        emits[self.request_step]()

    @action(emits=(render, reset))
    def forward_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render](Presentation(ctx.s1, ctx.s2, ctx.trace, ctx.result, ctx.tick_count, ctx.phase, busy=True))
        emits[self.reset]()

    @guard
    def running(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.RUNNING

    @guard
    def finished(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.COMPLETED

    @action(emits=(render, draw_completed))
    def display(self, ctx: ViewContext, snapshot: Snapshot, emits: Emits) -> None:
        ctx.s1 = snapshot.s1
        ctx.s2 = snapshot.s2
        ctx.trace = snapshot.trace
        ctx.result = snapshot.result
        ctx.tick_count = snapshot.tick_count
        ctx.phase = snapshot.phase
        emits[self.render](Presentation(snapshot.s1, snapshot.s2, snapshot.trace, snapshot.result,
                                        snapshot.tick_count, snapshot.phase))
        emits[self.draw_completed]()

    @action(emits=(render, draw_completed))
    def display_pending(self, ctx: ViewContext, snapshot: Snapshot, emits: Emits) -> None:
        ctx.s1 = snapshot.s1
        ctx.s2 = snapshot.s2
        ctx.trace = snapshot.trace
        ctx.result = snapshot.result
        ctx.tick_count = snapshot.tick_count
        ctx.phase = snapshot.phase
        emits[self.render](Presentation(snapshot.s1, snapshot.s2, snapshot.trace, snapshot.result,
                                        snapshot.tick_count, snapshot.phase, busy=True))
        emits[self.draw_completed]()

    on_start = transition(source=idle, event=init_clicked, actions=(forward_start,), target=pending)
    on_next = transition(source=ready, event=next_clicked, actions=(forward_next,), target=pending)
    on_reset_ready = transition(source=ready, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_reset_completed = transition(source=completed, event=reset_clicked, actions=(forward_reset,), target=pending)
    on_draw_running = transition(source=pending, event=draw, guard=running, actions=(display,), target=ready)
    on_draw_finished = transition(source=pending, event=draw, guard=finished, actions=(display,), target=completed)
    on_draw_idle = transition(source=pending, event=draw, otherwise=True, actions=(display,), target=idle)
    ignore_pending_init = transition(source=pending, event=init_clicked, target=pending)
    ignore_pending_next = transition(source=pending, event=next_clicked, target=pending)
    ignore_pending_reset = transition(source=pending, event=reset_clicked, target=pending)
    ignore_idle_next = transition(source=idle, event=next_clicked, target=idle)
    ignore_idle_reset = transition(source=idle, event=reset_clicked, target=idle)
    ignore_ready_init = transition(source=ready, event=init_clicked, target=ready)
    ignore_completed_init = transition(source=completed, event=init_clicked, target=completed)
    ignore_completed_next = transition(source=completed, event=next_clicked, target=completed)
