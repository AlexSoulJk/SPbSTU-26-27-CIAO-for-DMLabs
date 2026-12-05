from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    Emits,
    State,
    ViewAutomaton,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import Edge, GraphData, Phase, Res, Snap, UiButtons, UiData, UiStatus


@dataclass
class ViewCtx(AutomatonContext):
    p: int = 0
    edges: tuple[Edge, ...] = ()
    mst: tuple[Edge, ...] = ()
    skipped: tuple[Edge, ...] = ()
    k: int = 0
    last_e: Edge | None = None
    last_res: Res = Res.NONE
    total_w: int = 0
    step: int = 0
    phase: Phase = Phase.IDLE


class KruskalView(ViewAutomaton[ViewCtx]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    reset_wait = State()
    final = State(final=True)

    @provided_command(external=True)
    def on_start_btn(self, data: GraphData) -> None: ...

    @provided_command(external=True)
    def on_next_btn(self) -> None: ...

    @provided_command(external=True)
    def on_reset_btn(self) -> None: ...

    @provided_command(external=True)
    def on_finish_btn(self) -> None: ...

    @provided_command
    def draw(self, snap: Snap) -> None: ...

    @required_command
    def start(self, data: GraphData) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command(external=True)
    def show_data(self, data: UiData) -> None: ...

    @required_command(external=True)
    def show_btns(self, btns: UiButtons) -> None: ...

    @required_command(external=True)
    def show_status(self, st: UiStatus) -> None: ...

    @guard(text="остов построен")
    def is_done(self, ctx: ViewCtx, snap: Snap) -> bool:
        return snap.phase is Phase.DONE

    @action
    def save_snap(self, ctx: ViewCtx, snap: Snap) -> None:
        ctx.p = snap.p
        ctx.edges = snap.edges
        ctx.mst = snap.mst
        ctx.skipped = snap.skipped
        ctx.k = snap.k
        ctx.last_e = snap.last_e
        ctx.last_res = snap.last_res
        ctx.total_w = snap.total_w
        ctx.step = snap.step
        ctx.phase = snap.phase

    @staticmethod
    def _make_status(ctx: ViewCtx) -> str:
        if ctx.phase is Phase.IDLE:
            return "Введите рёбра."
        if ctx.last_e is None:
            if ctx.phase is Phase.DONE:
                return "Граф пустой — остов не нужен."
            return "Рёбра отсортированы."

        e = ctx.last_e
        if ctx.last_res is Res.ADD:
            msg = f"Шаг {ctx.step}: добавлено ({e.u}, {e.v}), w={e.w}."
        else:
            msg = f"Шаг {ctx.step}: ({e.u}, {e.v}), w={e.w} пропущено (цикл)."

        if ctx.phase is Phase.DONE:
            return f"{msg} Готово, вес T = {ctx.total_w}."
        return msg

    @action(emits=(start, show_btns, show_status))
    def do_start(self, ctx: ViewCtx, data: GraphData, emits: Emits) -> None:
        emits[self.start](data)
        emits[self.show_btns](UiButtons(False, False, False, False, False))
        emits[self.show_status](UiStatus("Запуск..."))

    @action(emits=(tick, show_btns, show_status))
    def do_next(self, ctx: ViewCtx, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.show_btns](UiButtons(False, False, False, False, False))
        emits[self.show_status](UiStatus("Проверяем ребро..."))

    @action(emits=(show_data, show_btns, show_status, ret_comp))
    def do_draw(self, ctx: ViewCtx, emits: Emits) -> None:
        emits[self.show_data](
            UiData(
                p=ctx.p,
                edges=ctx.edges,
                mst=ctx.mst,
                skipped=ctx.skipped,
                k=ctx.k,
                last_e=ctx.last_e,
                last_res=ctx.last_res,
                total_w=ctx.total_w,
                step=ctx.step,
            )
        )
        if ctx.phase is Phase.RUN:
            btns = UiButtons(False, False, True, True, True)
        elif ctx.phase is Phase.DONE:
            btns = UiButtons(False, False, False, True, True)
        else:
            btns = UiButtons(True, True, False, False, True)
        emits[self.show_btns](btns)
        emits[self.show_status](UiStatus(self._make_status(ctx)))
        emits[self.ret_comp]()

    @action(emits=(reset, show_btns, show_status))
    def do_reset(self, ctx: ViewCtx, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.show_btns](UiButtons(False, False, False, False, False))
        emits[self.show_status](UiStatus("Сброс..."))

    @action(emits=(finish, show_btns, show_status))
    def do_finish(self, ctx: ViewCtx, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.show_btns](UiButtons(False, False, False, False, False))
        emits[self.show_status](UiStatus("Завершено."))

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


__all__ = ["KruskalView", "ViewCtx"]