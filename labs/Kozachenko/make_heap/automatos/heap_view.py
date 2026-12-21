"""View автомата Окучивания (MakeHeap)."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import (
    AutomatonContext, ViewAutomaton, State, Emits,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import (
    HeapInput, Phase, HeapSnapshot,
    DataPresentation, ControlsPresentation, StatusPresentation,
)


@dataclass
class HeapViewContext(AutomatonContext):
    values: tuple[int, ...] = ()
    i: int = 0
    l: int = 0
    r: int = 0
    m: int = 0
    swapped: bool = False
    ticks: int = 0
    phase: Phase = Phase.IDLE


class HeapView(ViewAutomaton[HeapViewContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    reset_wait = State()
    final = State(final=True)

    @provided_command(external=True)
    def on_start_btn(self, data: HeapInput) -> None: ...

    @provided_command(external=True)
    def on_next_btn(self) -> None: ...

    @provided_command(external=True)
    def on_reset_btn(self) -> None: ...

    @provided_command(external=True)
    def on_finish_btn(self) -> None: ...

    @provided_command
    def draw(self, snap: HeapSnapshot) -> None: ...

    @required_command
    def start(self, data: HeapInput) -> None: ...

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
    def is_done(self, ctx: HeapViewContext, snap: HeapSnapshot) -> bool:
        return snap.phase is Phase.DONE

    @action
    def save_snap(self, ctx: HeapViewContext, snap: HeapSnapshot) -> None:
        ctx.values = snap.values
        ctx.i = snap.i
        ctx.l = snap.l
        ctx.r = snap.r
        ctx.m = snap.m
        ctx.swapped = snap.swapped
        ctx.ticks = snap.ticks
        ctx.phase = snap.phase

    @staticmethod
    def _make_status(ctx: HeapViewContext) -> str:
        if ctx.phase is Phase.IDLE:
            return "Введите массив и нажмите «Старт»."
        if ctx.phase is Phase.DONE:
            return f"Готово: тиков {ctx.ticks}."
        return f"i={ctx.i}, m={ctx.m}, тиков {ctx.ticks}"

    @action(emits=(start, show_btns, show_status))
    def do_start(self, ctx: HeapViewContext, data: HeapInput, emits: Emits) -> None:
        emits[self.start](data)
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Инициализация..."))

    @action(emits=(tick, show_btns, show_status))
    def do_next(self, ctx: HeapViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Выполняется шаг..."))

    @action(emits=(show_data, show_btns, show_status, ret_comp))
    def do_draw(self, ctx: HeapViewContext, emits: Emits) -> None:
        emits[self.show_data](
            DataPresentation(
                values=ctx.values, i=ctx.i, l=ctx.l, r=ctx.r,
                m=ctx.m, swapped=ctx.swapped, ticks=ctx.ticks,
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
    def do_reset(self, ctx: HeapViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Сброс..."))

    @action(emits=(finish, show_btns, show_status, close_window))
    def do_finish(self, ctx: HeapViewContext, emits: Emits) -> None:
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