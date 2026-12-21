"""View алгоритма 1.8.4: показать выданный m и накопленный W."""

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

from ..contracts import (
    AlgorithmPhase,
    CalculationMode,
    ControlsPresentation,
    StartInput,
    StatusPresentation,
    TopologicalDataPresentation,
    TopologicalSnapshot,
    busy_controls,
    busy_step_controls,
    completed_controls,
    final_controls,
    idle_controls,
    running_step_controls,
)


@dataclass
class TopologicalViewContext(AutomatonContext):
    """Данные для показа: оставшийся L, выданный W и текущий m."""

    n: int = 0
    relation: tuple[int, ...] = ()
    initial_order: tuple[int, ...] = ()
    remaining: tuple[int, ...] = ()
    result: tuple[int, ...] = ()
    k: int = 0
    w: int = 0
    m: int = 0
    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    phase: AlgorithmPhase = AlgorithmPhase.IDLE


class TopologicalView(ViewAutomaton[TopologicalViewContext]):
    """Маршрутизирует команды Window и публикует состояние визуализации."""

    idle = State(initial=True)
    wait = State()
    show = State()
    completed = State()
    final = State(final=True)

    @provided_command(external=True)
    def start_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command(external=True)
    def finish_clicked(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TopologicalSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command(text="передать Controller следующий tick")
    def step(self) -> None: ...

    @required_command(text="внутренний tick View")
    def continue_view(self) -> None: ...

    @required_command(text="вернуть управление Controller")
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: TopologicalDataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="получен итоговый снимок")
    def snapshot_completed(self, ctx: TopologicalViewContext) -> bool:
        return ctx.phase is AlgorithmPhase.COMPLETED

    @guard(text="пошаговый режим и вычисление ещё идёт")
    def next_allowed(self, ctx: TopologicalViewContext) -> bool:
        return (
            ctx.phase is AlgorithmPhase.RUNNING
            and ctx.mode is CalculationMode.STEP_BY_STEP
        )

    @action
    def remember_start(self, ctx: TopologicalViewContext, request: StartInput) -> None:
        ctx.n = request.n
        ctx.relation = request.relation
        ctx.initial_order = request.order
        ctx.remaining = request.order
        ctx.result = ()
        ctx.k = request.n
        ctx.w = 0
        ctx.m = 0
        ctx.tick_count = 0
        ctx.mode = request.mode
        ctx.phase = AlgorithmPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: TopologicalViewContext,
        snapshot: TopologicalSnapshot,
    ) -> None:
        ctx.n = snapshot.n
        ctx.relation = snapshot.relation
        ctx.initial_order = snapshot.initial_order
        ctx.remaining = snapshot.order[: snapshot.k]
        ctx.result = snapshot.result[: snapshot.w]
        ctx.k = snapshot.k
        ctx.w = snapshot.w
        ctx.m = snapshot.m
        ctx.tick_count = snapshot.tick_count
        ctx.mode = snapshot.mode
        ctx.phase = snapshot.phase

    @action
    def reset_context(self, ctx: TopologicalViewContext) -> None:
        ctx.remaining = ctx.initial_order
        ctx.result = ()
        ctx.k = ctx.n
        ctx.w = 0
        ctx.m = 0
        ctx.tick_count = 0
        ctx.phase = AlgorithmPhase.IDLE

    @staticmethod
    def _data(ctx: TopologicalViewContext) -> TopologicalDataPresentation:
        return TopologicalDataPresentation(
            n=ctx.n,
            relation=ctx.relation,
            initial_order=ctx.initial_order,
            remaining=ctx.remaining,
            result=ctx.result,
            k=ctx.k,
            w=ctx.w,
            m=ctx.m,
            tick_count=ctx.tick_count,
            phase=ctx.phase,
            mode=ctx.mode,
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.start](StartInput(ctx.n, ctx.initial_order, ctx.relation, ctx.mode))
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](busy_controls())
        emits[self.render_status](
            StatusPresentation("Запуск: Controller ищет минимальный элемент…")
        )

    @action(emits=(render_data, render_status, continue_view))
    def show_snapshot(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is AlgorithmPhase.COMPLETED:
            text = (
                f"Готово: W = ({', '.join(map(str, ctx.result))}); "
                f"tick Controller = {ctx.tick_count}"
            )
        else:
            text = (
                f"Выдан минимальный m = {ctx.m}: W[{ctx.w}] := m; "
                f"L[k] перенесён на место j, k = {ctx.k}"
            )
        emits[self.render_status](StatusPresentation(text))
        emits[self.continue_view]()

    @action(emits=(ret_comp, render_controls, render_status))
    def finish_display(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        if ctx.phase is AlgorithmPhase.COMPLETED:
            emits[self.render_controls](completed_controls())
            emits[self.render_status](
                StatusPresentation(
                    f"Готово: W = ({', '.join(map(str, ctx.result))}) · "
                    f"tick Controller = {ctx.tick_count} = n² + 3n + 1"
                )
            )
        elif ctx.mode is CalculationMode.STEP_BY_STEP:
            emits[self.render_controls](running_step_controls())
            emits[self.render_status](
                StatusPresentation("Очередной элемент выдан. Нажмите «Следующий шаг».")
            )
        else:
            emits[self.render_controls](busy_controls())
            emits[self.render_status](
                StatusPresentation("Автоматический режим: поиск минимума продолжается…")
            )

    @action(emits=(step, render_controls, render_status))
    def request_next(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.step]()
        emits[self.render_controls](busy_step_controls())
        emits[self.render_status](
            StatusPresentation("Передаём Controller следующий tick…")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_reset(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](idle_controls())
        emits[self.render_status](
            StatusPresentation("Прогресс сброшен. Можно изменить вход и запустить снова.")
        )

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: TopologicalViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](final_controls())
        emits[self.render_status](StatusPresentation("Работа завершена."))

    on_start = transition(
        source=idle,
        event=start_clicked,
        actions=(remember_start, publish_start),
        target=wait,
    )
    on_draw = transition(
        source=wait,
        event=draw,
        actions=(apply_snapshot, show_snapshot),
        target=show,
    )
    on_completed_shown = transition(
        source=show,
        event=tick,
        guard=snapshot_completed,
        actions=(finish_display,),
        target=completed,
    )
    on_running_shown = transition(
        source=show,
        event=tick,
        otherwise=True,
        actions=(finish_display,),
        target=wait,
    )
    on_next = transition(
        source=wait,
        event=next_clicked,
        guard=next_allowed,
        actions=(request_next,),
        target=wait,
    )
    on_next_ignored = transition(
        source=wait,
        event=next_clicked,
        otherwise=True,
        target=wait,
    )
    on_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(reset_context, publish_reset),
        target=idle,
    )
    on_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["TopologicalView", "TopologicalViewContext"]
