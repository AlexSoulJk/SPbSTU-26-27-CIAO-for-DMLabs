"""View автомата Карты Карно (код Грея)."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import (
    AutomatonContext, ViewAutomaton, State, Emits,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import (
    KarnaughInput, Phase, KarnaughSnapshot,
    DataPresentation, ControlsPresentation, StatusPresentation,
)


@dataclass
class KarnaughViewContext(AutomatonContext):
    n: int = 3
    k: int = 1
    r: int = 2
    c: int = 4
    cur_i: int | None = None
    cur_j: int | None = None
    g_i: str = ""
    g_j: str = ""
    val: str = ""
    row_codes: tuple[str, ...] = ()
    col_codes: tuple[str, ...] = ()
    matrix: tuple[tuple[str, ...], ...] = ()
    step: int = 0
    ticks: int = 0
    phase: Phase = Phase.IDLE


class KarnaughView(ViewAutomaton[KarnaughViewContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    reset_wait = State()
    final = State(final=True)

    @provided_command(external=True)
    def on_start_btn(self, data: KarnaughInput) -> None: ...

    @provided_command(external=True)
    def on_next_btn(self) -> None: ...

    @provided_command(external=True)
    def on_reset_btn(self) -> None: ...

    @provided_command(external=True)
    def on_finish_btn(self) -> None: ...

    @provided_command
    def draw(self, snap: KarnaughSnapshot) -> None: ...

    @required_command
    def start(self, data: KarnaughInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_data(self, data: DataPresentation) -> None: ...

    @required_command(external=True)
    def show_btns(self, btns: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def show_status(self, st: StatusPresentation) -> None: ...

    @required_command(external=True)
    def close_window(self) -> None: ...

    @guard
    def is_done(self, ctx: KarnaughViewContext, snap: KarnaughSnapshot) -> bool:
        return snap.phase is Phase.DONE

    @action
    def save_snap(self, ctx: KarnaughViewContext, snap: KarnaughSnapshot) -> None:
        ctx.n = snap.n
        ctx.k = snap.k
        ctx.r = snap.r
        ctx.c = snap.c
        ctx.cur_i = snap.cur_i
        ctx.cur_j = snap.cur_j
        ctx.g_i = snap.g_i
        ctx.g_j = snap.g_j
        ctx.val = snap.val
        ctx.row_codes = snap.row_codes
        ctx.col_codes = snap.col_codes
        ctx.matrix = snap.matrix
        ctx.step = snap.step
        ctx.ticks = snap.ticks
        ctx.phase = snap.phase

    @staticmethod
    def _make_status(ctx: KarnaughViewContext) -> str:
        if ctx.phase is Phase.IDLE:
            return "Выберите n (1..6) и нажмите «Старт»."
        if ctx.phase is Phase.DONE:
            return f"Готово: {ctx.r * ctx.c} ячеек, тиков {ctx.ticks}."
        if ctx.cur_i is None or ctx.cur_j is None:
            return "Карта инициализирована."
        return f"Шаг {ctx.step}: M[{ctx.cur_i}, {ctx.cur_j}] = {ctx.val}, тиков {ctx.ticks}"

    @action(emits=(start, show_btns, show_status))
    def do_start(self, ctx: KarnaughViewContext, data: KarnaughInput, emits: Emits) -> None:
        emits[self.start](data)
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Инициализация..."))

    @action(emits=(tick, show_btns, show_status))
    def do_next(self, ctx: KarnaughViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Выполняется шаг..."))

    @action(emits=(show_data, show_btns, show_status, ret_comp))
    def do_draw(self, ctx: KarnaughViewContext, emits: Emits) -> None:
        emits[self.show_data](
            DataPresentation(
                n=ctx.n, k=ctx.k, r=ctx.r, c=ctx.c,
                cur_i=ctx.cur_i, cur_j=ctx.cur_j,
                g_i=ctx.g_i, g_j=ctx.g_j, val=ctx.val,
                row_codes=ctx.row_codes, col_codes=ctx.col_codes,
                matrix=ctx.matrix, step=ctx.step, ticks=ctx.ticks,
            )
        )
        if ctx.phase is Phase.RUN:
            btns = ControlsPresentation(False, False, True, True, True)
        elif ctx.phase is Phase.DONE:
            btns = ControlsPresentation(False, False, False, True, True)
        else:
            btns = ControlsPresentation(True, True, False, False, True)
        emits[self.show_btns](btns)
        emits[self.show_status](StatusPresentation(self._make_status(ctx)))
        emits[self.ret_comp]()

    @action(emits=(reset, show_btns, show_status))
    def do_reset(self, ctx: KarnaughViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Сброс..."))

    @action(emits=(finish, show_btns, show_status, close_window))
    def do_finish(self, ctx: KarnaughViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Завершено."))
        emits[self.close_window]()

    t_start = transition(source=idle, event=on_start_btn, actions=(do_start,), target=wait)
    t_start_ready = transition(source=ready, event=on_start_btn, actions=(do_start,), target=wait)
    t_start_completed = transition(source=completed, event=on_start_btn, actions=(do_start,), target=wait)
    t_start_wait = transition(source=wait, event=on_start_btn, actions=(do_start,), target=wait)
    t_start_reset = transition(source=reset_wait, event=on_start_btn, actions=(do_start,), target=wait)
    t_next = transition(source=ready, event=on_next_btn, actions=(do_next,), target=wait)
    t_draw_done = transition(source=wait, event=draw, guard=is_done, actions=(save_snap, do_draw), target=completed)
    t_draw_run = transition(source=wait, event=draw, otherwise=True, actions=(save_snap, do_draw), target=ready)
    t_draw_ready = transition(source=ready, event=draw, actions=(save_snap, do_draw), target=ready)
    t_reset_1 = transition(source=ready, event=on_reset_btn, actions=(do_reset,), target=reset_wait)
    t_reset_2 = transition(source=completed, event=on_reset_btn, actions=(do_reset,), target=reset_wait)
    t_reset_draw = transition(source=reset_wait, event=draw, actions=(save_snap, do_draw), target=idle)
    t_fin_1 = transition(source=idle, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_2 = transition(source=ready, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_3 = transition(source=completed, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_4 = transition(source=wait, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_5 = transition(source=reset_wait, event=on_finish_btn, actions=(do_finish,), target=final)