from __future__ import annotations
from dataclasses import dataclass
from ciao import (AutomatonContext, ViewAutomaton, State, action,
                  provided_command, required_command, transition, Emits)
from ..contracts import (ControlsPresentation, DataPresentation, PascalPhase,
                         StatusPresentation, DONE_CONTROLS, WAITING_CONTROLS)


@dataclass
class ViewContext(AutomatonContext):
    m: int = 0
    n: int = 0
    i: int = 0
    j: int = 0
    u: int = 0
    v: int = 0
    R: int | None = None
    A: tuple[int, ...] = ()
    rows: tuple[tuple[int, ...], ...] = ()
    phase: PascalPhase = PascalPhase.IDLE


class View(ViewAutomaton[ViewContext]):
    ready = State(initial=True)
    base = State()
    step = State()
    result = State()

    @provided_command
    def draw_base(self, A: tuple[int, ...]) -> None: ...
    @provided_command
    def draw_step(self, i: int, j: int, A: tuple[int, ...], u: int, v: int) -> None: ...
    @provided_command
    def draw_result(self, m: int, n: int, R: int) -> None: ...
    @provided_command(external=True)
    def frame_presented(self) -> None: ...
    @provided_command
    def reset(self) -> None: ...

    @required_command
    def ret_row(self) -> None: ...
    @required_command
    def ret_result(self) -> None: ...
    @required_command(external=True)
    def render_data(self, data: DataPresentation) -> None: ...
    @required_command(external=True)
    def render_controls(self, controls: ControlsPresentation) -> None: ...
    @required_command(external=True)
    def render_status(self, status: StatusPresentation) -> None: ...

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(phase=ctx.phase, m=ctx.m, n=ctx.n,
                                k=len(ctx.A) - 1 if ctx.A else 0,
                                i=ctx.i, j=ctx.j, A=ctx.A, u=ctx.u, v=ctx.v,
                                R=ctx.R, message="", rows=ctx.rows)

    @action(emits=(render_data, render_controls), text="cells(A)")
    def show_base_cells(self, ctx: ViewContext, A: tuple[int, ...], emits: Emits) -> None:
        ctx.A, ctx.rows, ctx.i, ctx.j = A, (A,), 0, 0
        ctx.phase = PascalPhase.RUNNING
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](WAITING_CONTROLS)

    @action(emits=(render_data, render_controls), text="cells(A)")
    def show_step_cells(self, ctx: ViewContext, i: int, j: int, A: tuple[int, ...],
                        u: int, v: int, emits: Emits) -> None:
        ctx.i, ctx.j, ctx.A, ctx.u, ctx.v = i, j, A, u, v
        ctx.rows = ctx.rows + (A,) if len(ctx.rows) == i else ctx.rows[:-1] + (A,)
        ctx.phase = PascalPhase.RUNNING
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](WAITING_CONTROLS)

    @action(emits=(render_data, render_controls), text="box")
    def show_result_box(self, ctx: ViewContext, m: int, n: int, R: int, emits: Emits) -> None:
        ctx.m, ctx.n, ctx.R, ctx.phase = m, n, R, PascalPhase.COMPLETED
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](WAITING_CONTROLS)

    @action(emits=(render_status, ret_row), text="baseCaption")
    def base_caption(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_status](StatusPresentation("Строка 0: все единицы"))
        emits[self.ret_row]()

    @action(emits=(render_status, ret_row), text="mark(j), sumCaption(i,j,u,v)")
    def step_caption(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_status](StatusPresentation(
            f"Строка {ctx.i}, столбец {ctx.j}: A[{ctx.j}] = {ctx.u} + {ctx.v} = {ctx.u + ctx.v}"))
        emits[self.ret_row]()

    @action(emits=(render_status, render_controls, ret_result), text="answer(m,n,R)")
    def result_answer(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_status](StatusPresentation(f"C({ctx.m}, {ctx.n}) = {ctx.R}"))
        emits[self.render_controls](DONE_CONTROLS)
        emits[self.ret_result]()

    @action(text="очистка кадра")
    def clear(self, ctx: ViewContext) -> None:
        ctx.m = ctx.n = ctx.i = ctx.j = ctx.u = ctx.v = 0
        ctx.R = None
        ctx.A = ()
        ctx.rows = ()
        ctx.phase = PascalPhase.IDLE

    on_draw_base = transition(source=ready, event=draw_base, actions=(show_base_cells,), target=base)
    on_base_shown = transition(source=base, event=frame_presented, actions=(base_caption,), target=ready)
    on_draw_step = transition(source=ready, event=draw_step, actions=(show_step_cells,), target=step)
    on_step_shown = transition(source=step, event=frame_presented, actions=(step_caption,), target=ready)
    on_draw_result = transition(source=ready, event=draw_result, actions=(show_result_box,), target=result)
    on_result_shown = transition(source=result, event=frame_presented, actions=(result_answer,), target=ready)
    on_reset_base = transition(source=base, event=reset, actions=(clear,), target=ready)
    on_reset_step = transition(source=step, event=reset, actions=(clear,), target=ready)
    on_reset_result = transition(source=result, event=reset, actions=(clear,), target=ready)