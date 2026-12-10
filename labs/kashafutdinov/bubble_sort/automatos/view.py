"""Автомат View алгоритма «Сортировка пузырьком»."""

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
    BubbleSnapshot,
    CalculationMode,
    ControlsPresentation,
    DataPresentation,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
)


@dataclass
class BubbleViewContext(AutomatonContext):
    """Текущее состояние визуализации пузырьковой сортировки."""

    values: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    i: int = 0
    j: int = 0
    compared_j: int | None = None
    compared_left: int | None = None
    compared_right: int | None = None
    sorted_tail: int = 0
    comparisons: int = 0
    swaps: int = 0
    tick_count: int = 0
    step_count: int = 0
    act: StepAction = StepAction.INIT
    phase: SnapshotPhase = SnapshotPhase.IDLE


class BubbleView(ViewAutomaton[BubbleViewContext]):
    """Преобразует снимки Controller в presentation-DTO (show_array) для UI."""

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
    def draw(self, snapshot: BubbleSnapshot) -> None: ...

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
    def is_step_mode(self, ctx: BubbleViewContext, request: StartInput) -> bool:
        return request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="получен финальный снимок")
    def is_completed_snapshot(
        self,
        ctx: BubbleViewContext,
        snapshot: BubbleSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def remember_start(self, ctx: BubbleViewContext, request: StartInput) -> None:
        ctx.values = request.values
        ctx.mode = request.mode
        ctx.i = 0
        ctx.j = 0
        ctx.compared_j = None
        ctx.compared_left = None
        ctx.compared_right = None
        ctx.sorted_tail = 0
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.act = StepAction.INIT
        ctx.phase = SnapshotPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: BubbleViewContext,
        snapshot: BubbleSnapshot,
    ) -> None:
        ctx.values = snapshot.values
        ctx.i = snapshot.i
        ctx.j = snapshot.j
        ctx.compared_j = snapshot.compared_j
        ctx.compared_left = snapshot.compared_left
        ctx.compared_right = snapshot.compared_right
        ctx.sorted_tail = snapshot.sorted_tail
        ctx.comparisons = snapshot.comparisons
        ctx.swaps = snapshot.swaps
        ctx.tick_count = snapshot.tick_count
        ctx.step_count = snapshot.step_count
        ctx.act = snapshot.act
        ctx.phase = snapshot.phase

    @action
    def reset_view_context(self, ctx: BubbleViewContext) -> None:
        ctx.i = 0
        ctx.j = 0
        ctx.compared_j = None
        ctx.compared_left = None
        ctx.compared_right = None
        ctx.sorted_tail = 0
        ctx.comparisons = 0
        ctx.swaps = 0
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.act = StepAction.INIT
        ctx.phase = SnapshotPhase.IDLE

    @staticmethod
    def _build_caption(ctx: BubbleViewContext) -> str:
        if ctx.act is StepAction.INIT:
            return f"Исходный массив из {len(ctx.values)} элементов (i = 0, j = 0)"
        if ctx.act is StepAction.SWAP and ctx.compared_j is not None:
            idx = ctx.compared_j
            return (
                f"Проход i = {ctx.i}: A[{idx}] = {ctx.compared_left} > "
                f"A[{idx + 1}] = {ctx.compared_right} → обмен элементов"
            )
        if ctx.act is StepAction.NO_SWAP and ctx.compared_j is not None:
            idx = ctx.compared_j
            return (
                f"Проход i = {ctx.i}: A[{idx}] = {ctx.compared_left} ≤ "
                f"A[{idx + 1}] = {ctx.compared_right} → порядок верный, без обмена"
            )
        return (
            f"Сортировка завершена: сравнений = {ctx.comparisons}, "
            f"обменов = {ctx.swaps}"
        )

    @classmethod
    def _build_data(cls, ctx: BubbleViewContext) -> DataPresentation:
        return DataPresentation(
            values=ctx.values,
            i=ctx.i,
            j=ctx.j,
            compared_j=ctx.compared_j,
            sorted_tail=ctx.sorted_tail,
            comparisons=ctx.comparisons,
            swaps=ctx.swaps,
            tick_count=ctx.tick_count,
            step_count=ctx.step_count,
            act=ctx.act,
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
    def publish_step_init(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation("Массив загружен. Нажмите «Следующий шаг»")
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_auto_init(
        self,
        ctx: BubbleViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Выполняется сортировка..."))
        emits[self.start](request)

    @action(emits=(start, render_controls, render_status))
    def launch_first_step(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется сравнение..."))
        emits[self.start](StartInput(ctx.values, ctx.mode))

    @action(emits=(ret_comp, render_controls, render_status))
    def launch_next_step(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется сравнение..."))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_step_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), "
                f"сравнений = {ctx.comparisons}, обменов = {ctx.swaps}, "
                f"tick = {ctx.tick_count}"
            )
        )

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_auto_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), tick = {ctx.tick_count}"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_completed_frame(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._completed_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Готово: {list(ctx.values)} "
                f"(сравнений = {ctx.comparisons}, обменов = {ctx.swaps}, "
                f"tick = {ctx.tick_count})"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_local_reset(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](StatusPresentation("Введите массив и выберите режим"))

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_controller_reset(self, ctx: BubbleViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](StatusPresentation("Введите массив и выберите режим"))

    @action(emits=(finish_cmd, render_controls, render_status))
    def publish_finish(self, ctx: BubbleViewContext, emits: Emits) -> None:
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


__all__ = ["BubbleView", "BubbleViewContext"]
