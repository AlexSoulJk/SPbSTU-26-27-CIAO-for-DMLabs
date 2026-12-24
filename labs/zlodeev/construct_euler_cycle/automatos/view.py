from __future__ import annotations
from dataclasses import dataclass
from ciao import (AutomatonContext, ViewAutomaton, State, action,
                  provided_command, required_command, transition, Emits)
from ..contracts import (DataPresentation, StatusPresentation, ControlsPresentation, WAITING_CONTROLS)


@dataclass
class ViewContext(AutomatonContext):
    v: int = 0
    z: int = 0
    Z: tuple[int, ...] = ()


class View(ViewAutomaton[ViewContext]):
    wait = State(initial=True)
    s_cyc = State()

    @provided_command
    def draw(self, v: int, z: int, Z: tuple[int, ...]) -> None: ...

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

    @action(emits=(render_data, render_controls), text="show_vertex(v)")
    def show_vertex(self, ctx: ViewContext, v: int, z: int, Z: tuple[int, ...],
                    emits: Emits) -> None:
        ctx.v, ctx.z, ctx.Z = v, z, Z
        emits[self.render_data](DataPresentation(highlight=v, cycle=Z, message=""))
        emits[self.render_controls](WAITING_CONTROLS)

    @action(emits=(render_data, render_status, ret_comp), text="show_cycle(z, Z)")
    def show_cycle(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](
            DataPresentation(highlight=ctx.v, cycle=ctx.Z, message=""))
        emits[self.render_status](StatusPresentation(
            f"Выдана вершина {ctx.v}; цикл: {' '.join(map(str, ctx.Z))}"))
        emits[self.ret_comp]()

    @action(text="очистка кадра")
    def clear(self, ctx: ViewContext) -> None:
        ctx.v = 0
        ctx.z = 0
        ctx.Z = ()

    on_draw = transition(source=wait, event=draw, actions=(show_vertex,), target=s_cyc)
    on_presented = transition(source=s_cyc, event=frame_presented,
                              actions=(show_cycle,), target=wait)
    on_reset = transition(source=s_cyc, event=reset, actions=(clear,), target=wait)