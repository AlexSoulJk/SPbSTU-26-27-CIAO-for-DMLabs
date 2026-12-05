"""Автомат View алгоритма «Слияние: объединение»."""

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
    PaintRange,
    PointerMark,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
    UnionSnapshot,
)


@dataclass
class UnionViewContext(AutomatonContext):
    """Текущее состояние визуализации объединения множеств."""

    list_a: tuple[int, ...] = ()
    list_b: tuple[int, ...] = ()
    list_c: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    pa: int = 1
    pb: int = 1
    q: int = 0
    act: StepAction = StepAction.INIT
    tick_count: int = 0
    step_count: int = 0
    compared_a_index: int | None = None
    compared_b_index: int | None = None
    added_value: int | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class UnionView(ViewAutomaton[UnionViewContext]):
    """Формирует примитивы draw_list, paint, pointer и caption для окна UI."""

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
    def draw(self, snapshot: UnionSnapshot) -> None: ...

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
    def is_step_mode(self, ctx: UnionViewContext, request: StartInput) -> bool:
        return request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="получен финальный снимок")
    def is_completed_snapshot(
        self,
        ctx: UnionViewContext,
        snapshot: UnionSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def remember_start(self, ctx: UnionViewContext, request: StartInput) -> None:
        ctx.list_a = request.list_a
        ctx.list_b = request.list_b
        ctx.list_c = ()
        ctx.mode = request.mode
        ctx.pa = 1
        ctx.pb = 1
        ctx.q = 0
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.added_value = None
        ctx.phase = SnapshotPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: UnionViewContext,
        snapshot: UnionSnapshot,
    ) -> None:
        ctx.list_a = snapshot.list_a
        ctx.list_b = snapshot.list_b
        ctx.list_c = snapshot.list_c
        ctx.pa = snapshot.pa
        ctx.pb = snapshot.pb
        ctx.q = snapshot.q
        ctx.act = snapshot.act
        ctx.tick_count = snapshot.tick_count
        ctx.step_count = snapshot.step_count
        ctx.compared_a_index = snapshot.compared_a_index
        ctx.compared_b_index = snapshot.compared_b_index
        ctx.added_value = snapshot.added_value
        ctx.phase = snapshot.phase

    @action
    def reset_view_context(self, ctx: UnionViewContext) -> None:
        ctx.list_c = ()
        ctx.pa = 1
        ctx.pb = 1
        ctx.q = 0
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_a_index = None
        ctx.compared_b_index = None
        ctx.added_value = None
        ctx.phase = SnapshotPhase.IDLE

    @staticmethod
    def _build_caption(ctx: UnionViewContext) -> str:
        ai = ctx.compared_a_index
        bi = ctx.compared_b_index
        if ctx.act is StepAction.INIT:
            return "Начальное состояние: pa = 1, pb = 1, список C пуст (q = 0)"
        if ctx.act is StepAction.FROM_A and ai is not None and bi is not None:
            return (
                f"A[{ai}] = {ctx.list_a[ai - 1]} < B[{bi}] = {ctx.list_b[bi - 1]}: "
                f"в C добавлен элемент {ctx.added_value} из A"
            )
        if ctx.act is StepAction.FROM_B and ai is not None and bi is not None:
            return (
                f"A[{ai}] = {ctx.list_a[ai - 1]} > B[{bi}] = {ctx.list_b[bi - 1]}: "
                f"в C добавлен элемент {ctx.added_value} из B"
            )
        if ctx.act is StepAction.BOTH and ai is not None and bi is not None:
            return (
                f"A[{ai}] = B[{bi}] = {ctx.added_value}: "
                "общий элемент добавлен один раз"
            )
        if ctx.act is StepAction.TAIL_A and ai is not None:
            return f"Дописываем остаток A: добавлен элемент A[{ai}] = {ctx.added_value}"
        if ctx.act is StepAction.TAIL_B and bi is not None:
            return f"Дописываем остаток B: добавлен элемент B[{bi}] = {ctx.added_value}"
        return f"Работа завершена: C = A ∪ B ({ctx.q} элементов)"

    @classmethod
    def _build_data(cls, ctx: UnionViewContext) -> DataPresentation:
        paints: list[PaintRange] = []
        if ctx.pa > 1:
            paints.append(PaintRange(row=1, start=1, end=ctx.pa - 1, color="gray"))
        if ctx.pb > 1:
            paints.append(PaintRange(row=2, start=1, end=ctx.pb - 1, color="gray"))
        if ctx.q >= 1 and ctx.act not in {StepAction.INIT, StepAction.END}:
            paints.append(PaintRange(row=3, start=ctx.q, end=ctx.q, color="green"))
        elif ctx.q >= 1 and ctx.act is StepAction.END:
            paints.append(PaintRange(row=3, start=1, end=ctx.q, color="green"))

        pointers: list[PointerMark] = [
            PointerMark(row=1, index=ctx.pa, label="pa"),
            PointerMark(row=2, index=ctx.pb, label="pb"),
        ]
        if ctx.q >= 1:
            pointers.append(PointerMark(row=3, index=ctx.q, label="e"))

        return DataPresentation(
            list_a=ctx.list_a,
            list_b=ctx.list_b,
            list_c=ctx.list_c,
            pa=ctx.pa,
            pb=ctx.pb,
            q=ctx.q,
            act=ctx.act,
            tick_count=ctx.tick_count,
            step_count=ctx.step_count,
            paints=tuple(paints),
            pointers=tuple(pointers),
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
    def publish_step_init(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation("Списки загружены. Нажмите «Следующий шаг»")
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_auto_init(
        self,
        ctx: UnionViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Строится объединение C = A ∪ B..."))
        emits[self.start](request)

    @action(emits=(start, render_controls, render_status))
    def launch_first_step(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.start](StartInput(ctx.list_a, ctx.list_b, ctx.mode))

    @action(emits=(ret_comp, render_controls, render_status))
    def launch_next_step(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_step_frame(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), |C| = {ctx.q}, tick = {ctx.tick_count}"
            )
        )

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_auto_frame(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), |C| = {ctx.q}, tick = {ctx.tick_count}"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_completed_frame(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._completed_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Готово: C = {list(ctx.list_c)}, всего tick = {ctx.tick_count}"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_local_reset(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите упорядоченные списки A и B и выберите режим")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_controller_reset(self, ctx: UnionViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите упорядоченные списки A и B и выберите режим")
        )

    @action(emits=(finish_cmd, render_controls, render_status))
    def publish_finish(self, ctx: UnionViewContext, emits: Emits) -> None:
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


__all__ = ["UnionView", "UnionViewContext"]
