"""View-автомат лабораторной работы: алгоритм Евклида (поиск НОД)."""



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

    ControlsPresentation,

    DataPresentation,

    EuclidSnapshot,

    ExecutionMode,

    SnapshotPhase,

    StartInput,

    StatusPresentation,

    StepRecord,

)





@dataclass

class ViewContext(AutomatonContext):

    """Последние доменные данные от Controller для отрисовки в окне."""



    initial_a: int = 0

    initial_b: int = 0

    a: int = 0

    b: int = 0

    r: int | None = None

    last_a: int | None = None

    last_b: int | None = None

    last_quotient: int | None = None

    step_count: int = 0

    tick_count: int = 0

    history: tuple[StepRecord, ...] = ()

    phase: SnapshotPhase = SnapshotPhase.IDLE





class EuclidView(ViewAutomaton[ViewContext]):

    """Связывает события Tkinter Window с EuclidController и формирует DTO."""



    idle = State(initial=True)

    step_pending = State()

    step_ready = State()

    auto_running = State()

    completed = State()

    reset_pending = State()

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

    def draw(self, snapshot: EuclidSnapshot) -> None: ...



    @required_command

    def start(self, request: StartInput) -> None: ...



    @required_command

    def tick(self) -> None: ...



    @required_command

    def reset(self) -> None: ...



    @required_command

    def finish(self) -> None: ...



    @required_command

    def ret_comp(self) -> None: ...



    @required_command(external=True)

    def render_data(self, presentation: DataPresentation) -> None: ...



    @required_command(external=True)

    def render_controls(self, presentation: ControlsPresentation) -> None: ...



    @required_command(external=True)

    def render_status(self, presentation: StatusPresentation) -> None: ...



    @guard(text="b == 0 сразу на входе")

    def is_zero_b(self, ctx: ViewContext, request: StartInput) -> bool:

        return request.b == 0



    @guard(text="выбран пошаговый режим и b > 0")

    def is_step_mode(self, ctx: ViewContext, request: StartInput) -> bool:

        return request.b > 0 and request.mode is ExecutionMode.STEP_BY_STEP



    @guard(text="получен итоговый снимок")

    def is_completed_snapshot(

        self,

        ctx: ViewContext,

        snapshot: EuclidSnapshot,

    ) -> bool:

        return snapshot.phase is SnapshotPhase.COMPLETED



    @action

    def apply_snapshot(

        self,

        ctx: ViewContext,

        snapshot: EuclidSnapshot,

    ) -> None:

        ctx.initial_a = snapshot.initial_a

        ctx.initial_b = snapshot.initial_b

        ctx.a = snapshot.a

        ctx.b = snapshot.b

        ctx.r = snapshot.r

        ctx.last_a = snapshot.last_a

        ctx.last_b = snapshot.last_b

        ctx.last_quotient = snapshot.last_quotient

        ctx.step_count = snapshot.step_count

        ctx.tick_count = snapshot.tick_count

        ctx.history = snapshot.history

        ctx.phase = snapshot.phase



    @staticmethod

    def _data(ctx: ViewContext) -> DataPresentation:

        return DataPresentation(

            initial_a=ctx.initial_a,

            initial_b=ctx.initial_b,

            a=ctx.a,

            b=ctx.b,

            r=ctx.r,

            last_a=ctx.last_a,

            last_b=ctx.last_b,

            last_quotient=ctx.last_quotient,

            step_count=ctx.step_count,

            tick_count=ctx.tick_count,

            history=ctx.history,

            completed=ctx.phase is SnapshotPhase.COMPLETED,

        )



    @staticmethod

    def _idle_controls() -> ControlsPresentation:

        return ControlsPresentation(

            show_init=True,

            inputs_enabled=True,

            show_next=False,

            next_enabled=False,

            show_reset=False,

            reset_enabled=False,

            show_finish=False,

            finish_enabled=False,

        )



    @staticmethod

    def _busy_controls(*, show_next: bool) -> ControlsPresentation:

        return ControlsPresentation(

            show_init=False,

            inputs_enabled=False,

            show_next=show_next,

            next_enabled=False,

            show_reset=show_next,

            reset_enabled=False,

            show_finish=show_next,

            finish_enabled=False,

        )



    @staticmethod

    def _step_ready_controls() -> ControlsPresentation:

        return ControlsPresentation(

            show_init=False,

            inputs_enabled=False,

            show_next=True,

            next_enabled=True,

            show_reset=True,

            reset_enabled=True,

            show_finish=True,

            finish_enabled=True,

        )



    @staticmethod

    def _completed_controls() -> ControlsPresentation:

        return ControlsPresentation(

            show_init=False,

            inputs_enabled=False,

            show_next=False,

            next_enabled=False,

            show_reset=True,

            reset_enabled=True,

            show_finish=True,

            finish_enabled=True,

        )



    @staticmethod

    def _status_text(ctx: ViewContext) -> str:

        if ctx.phase is SnapshotPhase.IDLE:

            return "Введите натуральные числа a и b, выберите режим и нажмите «Начать»"

        if ctx.phase is SnapshotPhase.COMPLETED:

            return (

                f"Готово: НОД({ctx.initial_a}, {ctx.initial_b}) = {ctx.a} "

                f"(итераций k = {ctx.step_count}, проверок tick = {ctx.tick_count})"

            )

        if ctx.step_count == 0:

            return f"Инициализация: a = {ctx.a}, b = {ctx.b}. Нажмите «Следующий шаг»"

        return (

            f"Шаг {ctx.step_count}: {ctx.last_a} = {ctx.last_quotient} * {ctx.last_b} "

            f"+ {ctx.r} -> новые (a, b) = ({ctx.a}, {ctx.b})"

        )



    @action(emits=(start, render_controls, render_status))

    def publish_start(

        self,

        ctx: ViewContext,

        request: StartInput,

        emits: Emits,

    ) -> None:

        emits[self.start](request)

        emits[self.render_controls](

            self._busy_controls(

                show_next=request.b > 0 and request.mode is ExecutionMode.STEP_BY_STEP

            )

        )

        emits[self.render_status](StatusPresentation("Запуск алгоритма Евклида..."))



    @action(emits=(tick, render_controls, render_status))

    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:

        emits[self.tick]()

        emits[self.render_controls](self._busy_controls(show_next=True))

        emits[self.render_status](StatusPresentation("Выполняется деление с остатком..."))



    @action(emits=(render_data, render_controls, render_status, ret_comp))

    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:

        emits[self.render_data](self._data(ctx))

        if ctx.phase is SnapshotPhase.RUNNING:

            controls = self._step_ready_controls()

        elif ctx.phase is SnapshotPhase.COMPLETED:

            controls = self._completed_controls()

        else:

            controls = self._idle_controls()

        emits[self.render_controls](controls)

        emits[self.render_status](StatusPresentation(self._status_text(ctx)))

        emits[self.ret_comp]()



    @action(emits=(reset, render_controls, render_status))

    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:

        emits[self.reset]()

        emits[self.render_controls](self._busy_controls(show_next=False))

        emits[self.render_status](StatusPresentation("Выполняется сброс..."))



    @action(emits=(finish, render_controls, render_status))

    def publish_finish(self, ctx: ViewContext, emits: Emits) -> None:

        emits[self.finish]()

        emits[self.render_controls](self._busy_controls(show_next=False))

        emits[self.render_status](StatusPresentation("Работа завершена"))



    on_zero_b_init = transition(

        source=idle,

        event=init_clicked,

        guard=is_zero_b,

        actions=(publish_start,),

        target=step_pending,

    )

    on_step_init = transition(

        source=idle,

        event=init_clicked,

        guard=is_step_mode,

        actions=(publish_start,),

        target=step_pending,

    )

    on_auto_init = transition(

        source=idle,

        event=init_clicked,

        otherwise=True,

        actions=(publish_start,),

        target=auto_running,

    )



    on_next = transition(

        source=step_ready,

        event=next_clicked,

        actions=(publish_next,),

        target=step_pending,

    )



    on_step_draw_completed = transition(

        source=step_pending,

        event=draw,

        guard=is_completed_snapshot,

        actions=(apply_snapshot, publish_snapshot),

        target=completed,

    )

    on_step_draw_running = transition(

        source=step_pending,

        event=draw,

        otherwise=True,

        actions=(apply_snapshot, publish_snapshot),

        target=step_ready,

    )

    on_auto_draw = transition(

        source=auto_running,

        event=draw,

        actions=(apply_snapshot, publish_snapshot),

        target=completed,

    )



    on_step_reset = transition(

        source=step_ready,

        event=reset_clicked,

        actions=(publish_reset,),

        target=reset_pending,

    )

    on_completed_reset = transition(

        source=completed,

        event=reset_clicked,

        actions=(publish_reset,),

        target=reset_pending,

    )

    on_reset_draw = transition(

        source=reset_pending,

        event=draw,

        actions=(apply_snapshot, publish_snapshot),

        target=idle,

    )



    on_step_finish = transition(

        source=step_ready,

        event=finish_clicked,

        actions=(publish_finish,),

        target=final,

    )

    on_completed_finish = transition(

        source=completed,

        event=finish_clicked,

        actions=(publish_finish,),

        target=final,

    )





__all__ = ["EuclidView", "ViewContext"]
