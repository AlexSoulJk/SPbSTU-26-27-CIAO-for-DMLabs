"""Автомат View алгоритма «Быстрая сортировка»."""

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
    QuicksortSnapshot,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
    StepAction,
)


@dataclass
class QuicksortViewContext(AutomatonContext):
    """Текущее состояние визуализации и последнего кадра."""

    array: tuple[int, ...] = ()
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    l: int = 1
    r: int = 0
    i: int = 0
    j: int = 1
    pivot: int | None = None
    pivot_pos: int | None = None
    stack: tuple[tuple[int, int], ...] = ()
    fixed_indices: tuple[int, ...] = ()
    act: StepAction = StepAction.INIT
    tick_count: int = 0
    step_count: int = 0
    compared_index: int | None = None
    compared_value: int | None = None
    swapped_pair: tuple[int, int] | None = None
    phase: SnapshotPhase = SnapshotPhase.IDLE


class QuicksortView(ViewAutomaton[QuicksortViewContext]):
    """Формирует примитивы кадра (paint, pointer, caption) для UI."""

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
    def draw(self, snapshot: QuicksortSnapshot) -> None: ...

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
    def is_step_mode(self, ctx: QuicksortViewContext, request: StartInput) -> bool:
        return request.mode is CalculationMode.STEP_BY_STEP

    @guard(text="получен финальный снимок")
    def is_completed_snapshot(
        self,
        ctx: QuicksortViewContext,
        snapshot: QuicksortSnapshot,
    ) -> bool:
        return snapshot.phase is SnapshotPhase.COMPLETED

    @action
    def remember_start(self, ctx: QuicksortViewContext, request: StartInput) -> None:
        ctx.array = request.array
        ctx.mode = request.mode
        ctx.l = 1
        ctx.r = len(request.array)
        ctx.i = 0
        ctx.j = 1
        ctx.pivot = None
        ctx.pivot_pos = None
        ctx.stack = ()
        ctx.fixed_indices = ()
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.phase = SnapshotPhase.IDLE

    @action
    def apply_snapshot(
        self,
        ctx: QuicksortViewContext,
        snapshot: QuicksortSnapshot,
    ) -> None:
        ctx.array = snapshot.array
        ctx.l = snapshot.l
        ctx.r = snapshot.r
        ctx.i = snapshot.i
        ctx.j = snapshot.j
        ctx.pivot = snapshot.pivot
        ctx.pivot_pos = snapshot.pivot_pos
        ctx.stack = snapshot.stack
        ctx.fixed_indices = snapshot.fixed_indices
        ctx.act = snapshot.act
        ctx.tick_count = snapshot.tick_count
        ctx.step_count = snapshot.step_count
        ctx.compared_index = snapshot.compared_index
        ctx.compared_value = snapshot.compared_value
        ctx.swapped_pair = snapshot.swapped_pair
        ctx.phase = snapshot.phase

    @action
    def reset_view_context(self, ctx: QuicksortViewContext) -> None:
        ctx.l = 1
        ctx.r = len(ctx.array)
        ctx.i = 0
        ctx.j = 1
        ctx.pivot = None
        ctx.pivot_pos = None
        ctx.stack = ()
        ctx.fixed_indices = ()
        ctx.act = StepAction.INIT
        ctx.tick_count = 0
        ctx.step_count = 0
        ctx.compared_index = None
        ctx.compared_value = None
        ctx.swapped_pair = None
        ctx.phase = SnapshotPhase.IDLE

    @staticmethod
    def _build_caption(ctx: QuicksortViewContext) -> str:
        if ctx.act is StepAction.INIT:
            return "Начальное состояние: нажмите «Следующий шаг» для запуска Quicksort"
        if ctx.act is StepAction.PARTITION_START:
            return (
                f"Partition({ctx.l}, {ctx.r}): опорный элемент "
                f"x = A[{ctx.r}] = {ctx.pivot}, инициализация i = {ctx.i}, j = {ctx.j}"
            )
        if ctx.act is StepAction.SWAP and ctx.swapped_pair is not None:
            idx_i, idx_j = ctx.swapped_pair
            if idx_i == idx_j:
                return (
                    f"A[{idx_j}] = {ctx.compared_value} ≤ {ctx.pivot}: "
                    f"i := {idx_i}, элемент остаётся на месте (A[{idx_i}] ↔ A[{idx_j}]), "
                    f"j := {ctx.j}"
                )
            return (
                f"A[{idx_j}] = {ctx.compared_value} ≤ {ctx.pivot}: "
                f"i := {idx_i}, обмен A[{idx_i}] ↔ A[{idx_j}], j := {ctx.j}"
            )
        if ctx.act is StepAction.SKIP and ctx.compared_index is not None:
            return (
                f"A[{ctx.compared_index}] = {ctx.compared_value} > {ctx.pivot}: "
                f"элемент остаётся в зоне > x, сдвиг j := {ctx.j}"
            )
        if ctx.act is StepAction.PLACE_PIVOT and ctx.swapped_pair is not None:
            p, r = ctx.swapped_pair
            if p == r:
                return (
                    f"Конец цикла Partition: опорный x = {ctx.pivot} остаётся "
                    f"на своём месте A[{p}]"
                )
            return (
                f"Конец цикла Partition: обмен A[{p}] ↔ A[{r}], "
                f"опорный x = {ctx.pivot} встал на своё место A[{p}]"
            )
        return "Стек подмассивов пуст: массив полностью отсортирован по возрастанию"

    @classmethod
    def _build_data(cls, ctx: QuicksortViewContext) -> DataPresentation:
        n = len(ctx.array)
        paints: list[PaintRange] = []
        pointers: list[PointerMark] = []

        if ctx.act is StepAction.END:
            if n > 0:
                paints.append(PaintRange(start=1, end=n, color="green"))
        elif ctx.act is StepAction.PLACE_PIVOT and ctx.pivot_pos is not None:
            if n > 0:
                paints.append(PaintRange(start=1, end=n, color="gray"))
            p = ctx.pivot_pos
            if ctx.l < p - 1:
                paints.append(PaintRange(start=ctx.l, end=p - 1, color="le"))
            if p + 1 < ctx.r:
                paints.append(PaintRange(start=p + 1, end=ctx.r, color="gt"))
            for idx in ctx.fixed_indices:
                paints.append(PaintRange(start=idx, end=idx, color="green"))
            pointers.extend(
                (
                    PointerMark(index=p, label="p", side="top"),
                    PointerMark(index=ctx.l, label="l", side="bottom"),
                    PointerMark(index=ctx.r, label="r", side="bottom"),
                )
            )
        elif ctx.act in {
            StepAction.PARTITION_START,
            StepAction.SWAP,
            StepAction.SKIP,
        }:
            if n > 0:
                paints.append(PaintRange(start=1, end=n, color="gray"))
            paints.append(PaintRange(start=ctx.l, end=ctx.r, color="white"))
            if ctx.i >= ctx.l:
                paints.append(PaintRange(start=ctx.l, end=ctx.i, color="le"))
            if ctx.j - 1 >= ctx.i + 1:
                paints.append(
                    PaintRange(start=ctx.i + 1, end=ctx.j - 1, color="gt")
                )
            paints.append(PaintRange(start=ctx.r, end=ctx.r, color="pivot"))
            for idx in ctx.fixed_indices:
                paints.append(PaintRange(start=idx, end=idx, color="green"))
            pointers.extend(
                (
                    PointerMark(index=ctx.i, label="i", side="top"),
                    PointerMark(index=ctx.j, label="j", side="top"),
                    PointerMark(index=ctx.l, label="l", side="bottom"),
                    PointerMark(index=ctx.r, label="r", side="bottom"),
                )
            )

        return DataPresentation(
            array=ctx.array,
            l=ctx.l,
            r=ctx.r,
            i=ctx.i,
            j=ctx.j,
            pivot=ctx.pivot,
            stack=ctx.stack,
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
    def publish_step_init(self, ctx: QuicksortViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation("Массив загружен. Нажмите «Следующий шаг»")
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_auto_init(
        self,
        ctx: QuicksortViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Выполняется сортировка..."))
        emits[self.start](request)

    @action(emits=(start, render_controls, render_status))
    def launch_first_step(self, ctx: QuicksortViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.start](StartInput(ctx.array, ctx.mode))

    @action(emits=(ret_comp, render_controls, render_status))
    def launch_next_step(self, ctx: QuicksortViewContext, emits: Emits) -> None:
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется шаг..."))
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_step_frame(self, ctx: QuicksortViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._step_controls(enabled=True))
        emits[self.render_status](
            StatusPresentation(
                f"Шаг {ctx.step_count} ({ctx.act.value}), tick = {ctx.tick_count}"
            )
        )

    @action(emits=(render_data, render_controls, render_status, ret_comp))
    def publish_auto_frame(self, ctx: QuicksortViewContext, emits: Emits) -> None:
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
        ctx: QuicksortViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._completed_controls())
        emits[self.render_status](
            StatusPresentation(
                f"Готово: массив отсортирован, шагов = {ctx.step_count}, "
                f"всего tick = {ctx.tick_count}"
            )
        )
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_local_reset(self, ctx: QuicksortViewContext, emits: Emits) -> None:
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите числовой массив A и выберите режим")
        )

    @action(emits=(reset, render_data, render_controls, render_status))
    def publish_controller_reset(
        self,
        ctx: QuicksortViewContext,
        emits: Emits,
    ) -> None:
        emits[self.reset]()
        emits[self.render_data](self._build_data(ctx))
        emits[self.render_controls](self._idle_controls())
        emits[self.render_status](
            StatusPresentation("Введите числовой массив A и выберите режим")
        )

    @action(emits=(finish_cmd, render_controls, render_status))
    def publish_finish(self, ctx: QuicksortViewContext, emits: Emits) -> None:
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


__all__ = ["QuicksortView", "QuicksortViewContext"]
