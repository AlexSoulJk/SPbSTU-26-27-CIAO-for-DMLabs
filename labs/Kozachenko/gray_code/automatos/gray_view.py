"""View автомата Кода Грея ."""
from __future__ import annotations
from dataclasses import dataclass
from ciao import (
    AutomatonContext, ViewAutomaton, State, Emits,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import (
    GrayInput, Phase, GraySnapshot,
    DataPresentation, ControlsPresentation, StatusPresentation,
)


@dataclass
class GrayViewContext(AutomatonContext):
    n: int = 3
    G: tuple[int, ...] = ()
    i: int = 1
    p: int = 0
    step: int = 0
    phase: Phase = Phase.IDLE


class GrayView(ViewAutomaton[GrayViewContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    reset_wait = State()
    final = State(final=True)

    @provided_command(external=True)
    def on_start_btn(self, data: GrayInput) -> None: ...

    @provided_command(external=True)
    def on_next_btn(self) -> None: ...

    @provided_command(external=True)
    def on_reset_btn(self) -> None: ...

    @provided_command(external=True)
    def on_finish_btn(self) -> None: ...

    @provided_command
    def draw(self, snap: GraySnapshot) -> None: ...

    @required_command
    def start(self, data: GrayInput) -> None: ...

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

    @guard
    def is_done(self, ctx: GrayViewContext, snap: GraySnapshot) -> bool:
        return snap.phase is Phase.DONE

    @action
    def save_snap(self, ctx: GrayViewContext, snap: GraySnapshot) -> None:
        ctx.n = snap.n
        ctx.G = snap.G
        ctx.i = snap.i
        ctx.p = snap.p
        ctx.step = snap.step
        ctx.phase = snap.phase

    @staticmethod
    def _make_status(ctx: GrayViewContext) -> str:
        if ctx.phase is Phase.IDLE:
            return "Выберите n (от 1 до 8) и нажмите «Старт»."
        g_str = "".join(str(b) for b in ctx.G)
        if ctx.phase is Phase.DONE:
            return f"Готово: код Грея {g_str} (шагов {ctx.step})."
        return f"Шаг {ctx.step}: i={ctx.i}, p={ctx.p}, G={g_str}"

    @action(emits=(start, show_btns, show_status))
    def do_start(self, ctx: GrayViewContext, data: GrayInput, emits: Emits) -> None:
        emits[self.start](data)
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Инициализация..."))

    @action(emits=(tick, show_btns, show_status))
    def do_next(self, ctx: GrayViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Выполняется шаг..."))

    @action(emits=(show_data, show_btns, show_status, ret_comp))
    def do_draw(self, ctx: GrayViewContext, emits: Emits) -> None:
        emits[self.show_data](
            DataPresentation(n=ctx.n, G=ctx.G, i=ctx.i, p=ctx.p, step=ctx.step)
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
    def do_reset(self, ctx: GrayViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Сброс..."))

    @action(emits=(finish, show_btns, show_status))
    def do_finish(self, ctx: GrayViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.show_btns](ControlsPresentation(False, False, False, False, False))
        emits[self.show_status](StatusPresentation("Завершено."))

    t_start = transition(source=idle, event=on_start_btn, actions=(do_start,), target=wait)
    t_next = transition(source=ready, event=on_next_btn, actions=(do_next,), target=wait)
    t_draw_done = transition(source=wait, event=draw, guard=is_done, actions=(save_snap, do_draw), target=completed)
    t_draw_run = transition(source=wait, event=draw, otherwise=True, actions=(save_snap, do_draw), target=ready)
    t_reset_1 = transition(source=ready, event=on_reset_btn, actions=(do_reset,), target=reset_wait)
    t_reset_2 = transition(source=completed, event=on_reset_btn, actions=(do_reset,), target=reset_wait)
    t_reset_draw = transition(source=reset_wait, event=draw, actions=(save_snap, do_draw), target=idle)
    t_fin_1 = transition(source=idle, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_2 = transition(source=ready, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_3 = transition(source=completed, event=on_finish_btn, actions=(do_finish,), target=final)
    t_fin_3 = transition(source=completed, event=on_finish_btn, actions=(do_finish,), target=final)