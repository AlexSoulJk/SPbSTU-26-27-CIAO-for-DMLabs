"""Автомат View алгоритма «Слияние: включение»."""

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
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    InclusionSnapshot,
    PaintRange,
    PointerMark,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
)


@dataclass
class InclusionViewContext(AutomatonContext):
    """Текущее состояние визуализации и последнего кадра."""

    list_a: tuple[int, ...] = ()
    list_b: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    pa: int = 1
    pb: int = 1
    act: StepAction = StepAction.INIT
    res: int = -1
    tick_count: int = 0
    step_count: int = 0
    compared_a_index: int | None = None
    compared_b_index: int | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class InclusionView(ViewAutomaton[InclusionViewContext]):
    """Формирует примитивы кадра (draw_list, paint, pointer, caption) для UI."""

    idle = State(initial=True)
    ready_to_start = State()
    step_pending = State()
    step_ready = State()
    continuous_running = State()
    completed = State()
    final = State(final=True)

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command(external=True)
    def finish_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: InclusionSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish_cmd(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="выбран пошаговый режим")
    def is_step_mode(self, ctx: InclusionViewContext, request: StartInput) -> bool:
        return request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="получен финальный снимок")
    def is_completed_snapshot(
        self,
        ctx: InclusionViewContext,
        snapshot: InclusionSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def remember_start(self, ctx: InclusionViewContext, request: StartInput) -> None:
        ctx.list_a = request.list_a
        ctx.list_b = request.list_b
        ctx.mode = request.mode
        ctx.pa = 1
        ctx.pb = 1
        ctx.act = StepAction.INIT
        ctx.res = -1
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.phase = SnapshotPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: InclusionViewContext,
        snapshot: InclusionSnapshot,
    ) -> None:
        ctx.list_a = snapshot.list_a
        ctx.list_b = snapshot.list_b
        ctx.pa = snapshot.pa
        ctx.pb = snapshot.pb
        ctx.act = snapshot.act
        ctx.res = snapshot.res
        ctx.tick_count = snapshot.tick_count
        ctx.step_count = snapshot.step_count
        ctx.compared_a_index = snapshot.compared_a_index
        ctx.compared_b_index = snapshot.compared_b_index
        ctx.phase = snapshot.phase

    @action
    def reset_view_context(self, ctx: InclusionViewContext) -> None:
        ctx.pa = 1
        ctx.pb = 1
        ctx.act = StepAction.INIT
        ctx.res = -1
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.phase = SnapshotPhase.IDLE

    @staticmethod
    def _build_caption(ctx: InclusionViewContext) -> str:
        ai = ctx.compared_a_index
        bi = ctx.compared_b_index
        if ctx.act is StepAction.INIT:
            return "Начальное состояние: указатели pa = 1, pb = 1"
        if ctx.act is StepAction.SKIP and ai is not None and bi is not None:
            return (
                f"A[{ai}] = {ctx.list_a[ai - 1]} > B[{bi}] = {ctx.list_b[bi - 1]}: "
                "элемент B пропущен (pb := pb + 1)"
            )
        if ctx.act is StepAction.MATCH and ai is not None and bi is not None:
            return (
                f"A[{ai}] = B[{bi}] = {ctx.list_a[ai - 1]}: "
                "элемент найден в B (pa := pa + 1, pb := pb + 1)"
            )
        if ctx.act is StepAction.MISS and ai is not None and bi is not None:
            return (
                f"A[{ai}] = {ctx.list_a[ai - 1]} < B[{bi}] = {ctx.list_b[bi - 1]}: "
                "элемента нет в B → ответ: 0 (A ⊄ B)"
            )
        if ctx.res == 1:
            return "Цикл завершён (pa = nil): все элементы A найдены → ответ: 1 (A ⊆ B)"
        return "Цикл завершён (pb = nil, в A остались элементы) → ответ: 0 (A ⊄ B)"

    @classmethod
    def _build_data(cls, ctx: InclusionViewContext) -> DataPresentation:
        paints: list[PaintRange] = []
        if ctx.pa > 1:
            paints.append(PaintRange(row=1, start=1, end=ctx.pa - 1, color="green"))
        if ctx.pb > 1:
            paints.append(PaintRange(row=2, start=1, end=ctx.pb - 1, color="gray"))
        if ctx.act is StepAction.MISS and ctx.pa <= len(ctx.list_a):
            paints.append(PaintRange(row=1, start=ctx.pa, end=ctx.pa, color="red"))

        pointers = (
            PointerMark(row=1, index=ctx.pa, label="pa"),
            PointerMark(row=2, index=ctx.pb, label="pb"),
        )
        return DataPresentation(
            list_a=ctx.list_a,
            list_b=ctx.list_b,
            pa=ctx.pa,
            pb=ctx.pb,
            act=ctx.act,
            res=ctx.res,
            tick_count=ctx.tick_count,
            step_count=ctx.step_count,
            paints=tuple(paints),
            pointers=pointers,
            caption=cls._build_caption(ctx),
        )

    @staticmethod
    def _idle_controls() -> ControlsPresentation:
        return ControlsPresentation(True, True, False, False, False, False)

    @staticmethod
    def _step_controls(*, enabled: bool) -> ControlsPresentation:
        return ControlsPresentation(False, False, True, enabled, True, False)

    @staticmethod
    def _running_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, False, False)

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, True, True)

    @action(emits=(render_data, render_controls, render_status))
    def publish_step_init(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation("Списки загружены. Нажмите «Следующий шаг»")
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_auto_init(
        self,
        ctx: InclusionViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Выполняется алгоритм..."))
        emits[self.start](request)

    @action(emits=(start, render_controls, render_status))
    def launch_first_step(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.start](StartInput(ctx.list_a, ctx.list_b, ctx.mode))

    @action(emits=(ret_comp, render_controls, render_status))
    def launch_next_step(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_step_frame(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), tick = {ctx.tick_count}"
            )
        )

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_auto_frame(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), tick = {ctx.tick_count}"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_completed_frame(
        self,
        ctx: InclusionViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._completed_controls())
        verdict = "A ⊆ B (1)" if ctx.res == 1 else "A ⊄ B (0)"
        emits[self.render_status](
            StatusPresentation(f"Готово: {verdict}, всего tick = {ctx.tick_count}")
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_local_reset(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите упорядоченные списки A и B и выберите режим")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_controller_reset(
        self,
        ctx: InclusionViewContext,
        emits: Emits,
    ) -> None:
        emits[self.reset]()
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите упорядоченные списки A и B и выберите режим")
        )

    @action(emits=(finish_cmd, render_controls, render_status))
    def publish_finish(self, ctx: InclusionViewContext, emits: Emits) -> None:
        emits[self.finish_cmd]()
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Работа завершена"))

    on_step_init = transition(
        source=idle,
        event=init_clicked,
        guard=is_step_mode,
        actions=(remember_start, publish_step_init),
        target=ready_to_start,
    )
    on_auto_init = transition(
        source=idle,
        event=init_clicked,
        otherwise=True,
        actions=(remember_start, publish_auto_init),
        target=continuous_running,
    )
    on_first_next = transition(
        source=ready_to_start,
        event=next_clicked,
        actions=(launch_first_step,),
        target=step_pending,
    )
    on_ready_reset = transition(
        source=ready_to_start,
        event=reset_clicked,
        actions=(reset_view_context, publish_local_reset),
        target=idle,
    )
    on_step_draw_completed = transition(
        source=step_pending,
        event=draw,
        guard=is_completed_snapshot,
        actions=(apply_snapshot, publish_completed_frame),
        target=completed,
    )
    on_step_draw_running = transition(
        source=step_pending,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_step_frame),
        target=step_ready,
    )
    on_next = transition(
        source=step_ready,
        event=next_clicked,
        actions=(launch_next_step,),
        target=step_pending,
    )
    on_step_reset = transition(
        source=step_ready,
        event=reset_clicked,
        actions=(reset_view_context, publish_controller_reset),
        target=idle,
    )
    on_auto_draw_completed = transition(
        source=continuous_running,
        event=draw,
        guard=is_completed_snapshot,
        actions=(apply_snapshot, publish_completed_frame),
        target=completed,
    )
    on_auto_draw_running = transition(
        source=continuous_running,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_auto_frame),
        target=continuous_running,
    )
    on_completed_reset = transition(
        source=completed,
        event=reset_clicked,
        actions=(reset_view_context, publish_controller_reset),
        target=idle,
    )
    on_completed_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["InclusionView", "InclusionViewContext"]
