"""View принимает снимки Controller и отдаёт их Window."""

from dataclasses import dataclass

from ciao import (
    AutomatonContext, Emit, Emits, State, ViewAutomaton, action,
    provided_command, required_command, transition,
)

from ..contracts import ControlsPresentation, GraphSnapshot, StartInput


@dataclass
class ViewContext(AutomatonContext):
    snapshot: GraphSnapshot | None = None


class DijkstraView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    ready = State()
    pending = State()

    @provided_command
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(external=True)
    def render_graph(self, snapshot: GraphSnapshot) -> None: ...

    @required_command(external=True)
    def render_table(self, snapshot: GraphSnapshot) -> None: ...

    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...

    @action
    def remember(self, ctx: ViewContext, snapshot: GraphSnapshot) -> None:
        ctx.snapshot = snapshot

    @action(emits=(render_graph, render_table, render_controls, ret_comp))
    def show(self, ctx: ViewContext, emits: Emits) -> None:
        assert ctx.snapshot is not None
        emits[self.render_graph](ctx.snapshot)
        emits[self.render_table](ctx.snapshot)
        more = any(
            queued and distance < float("inf")
            for queued, distance in zip(ctx.snapshot.in_queue, ctx.snapshot.distances)
        )
        emits[self.render_controls](ControlsPresentation(False, more))
        if not more:
            emits[self.ret_comp]()

    @action(emits=(start, render_controls))
    def begin(self, ctx: ViewContext, request: StartInput, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False))
        emits[self.start](request)

    @action(emits=(ret_comp, render_controls))
    def continue_run(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_controls](ControlsPresentation(False, False))
        emits[self.ret_comp]()

    on_start = transition(source=idle, event=start_clicked, actions=(begin,), target=pending)
    first_draw = transition(source=idle, event=draw, actions=(remember, show), target=ready)
    next_step = transition(source=ready, event=next_clicked, actions=(continue_run,), target=pending)
    following_draw = transition(source=pending, event=draw, actions=(remember, show), target=ready)
