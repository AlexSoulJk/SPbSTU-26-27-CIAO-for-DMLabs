"""View-автомат: принимает команды окна и отображает снимки Controller."""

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
    Mode,
    Phase,
    Snapshot,
    StartInput,
    StatusPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    a: tuple[int, ...] = ()
    b: tuple[int, ...] = ()
    mode: Mode = Mode.STEP_BY_STEP
    i: int = 0
    j: int = 0
    last_i: int | None = None
    last_j: int | None = None
    result: tuple[int, ...] = ()
    comparisons: int = 0
    matched: bool = False
    phase: Phase = Phase.IDLE


class IntersectionView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    step_ready = State()
    step_pending = State()
    continuous = State()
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
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def tick(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def finish(self) -> None: ...

    @required_command
    def draw_completed(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="пошаговый режим")
    def step_request(self, ctx: ViewContext, request: StartInput) -> bool:
        return request.mode is Mode.STEP_BY_STEP

    @guard(text="получен итоговый снимок")
    def completed_snapshot(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.COMPLETED

    @guard(text="вычисление продолжается")
    def running_snapshot(self, ctx: ViewContext, snapshot: Snapshot) -> bool:
        return snapshot.phase is Phase.RUNNING

    @action
    def remember(self, ctx: ViewContext, request: StartInput) -> None:
        ctx.a = request.a
        ctx.b = request.b
        ctx.mode = request.mode
        ctx.i = 0
        ctx.j = 0
        ctx.comparisons = 0
        ctx.last_i = None
        ctx.last_j = None
        ctx.result = ()
        ctx.matched = False
        ctx.phase = Phase.RUNNING

    @action
    def apply_snapshot(self, ctx: ViewContext, snapshot: Snapshot) -> None:
        ctx.a = snapshot.a
        ctx.b = snapshot.b
        ctx.i = snapshot.i
        ctx.j = snapshot.j
        ctx.last_i = snapshot.last_i
        ctx.last_j = snapshot.last_j
        ctx.result = snapshot.result
        ctx.comparisons = snapshot.comparisons
        ctx.matched = snapshot.matched
        ctx.phase = snapshot.phase

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(
            ctx.a,
            ctx.b,
            ctx.i,
            ctx.j,
            ctx.last_i,
            ctx.last_j,
            ctx.result,
            ctx.comparisons,
            ctx.matched,
            ctx.phase,
        )

    @staticmethod
    def _running_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, False, False)

    @staticmethod
    def _step_controls(enabled: bool) -> ControlsPresentation:
        return ControlsPresentation(False, False, True, enabled, False, False)

    @staticmethod
    def _completed_controls() -> ControlsPresentation:
        return ControlsPresentation(False, False, False, False, True, True)

    @staticmethod
    def _idle_controls() -> ControlsPresentation:
        return ControlsPresentation(True, True, False, False, False, False)

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))

        if request.mode is Mode.STEP_BY_STEP:
            controls = self._step_controls(enabled=True)
        else:
            controls = self._running_controls()

        emits[self.render_controls](controls)
        emits[self.render_status](StatusPresentation("Алгоритм запущен"))

    @action(emits=(tick, render_controls, render_status))
    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](self._step_controls(enabled=False))
        emits[self.render_status](StatusPresentation("Выполняется сравнение"))

    @action(emits=(render_data, render_controls, render_status, draw_completed))
    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))

        if ctx.phase is Phase.RUNNING and ctx.mode is Mode.STEP_BY_STEP:
            controls = self._step_controls(enabled=True)
            status = "Можно выполнить следующий шаг"
        elif ctx.phase is Phase.RUNNING:
            controls = self._running_controls()
            status = "Вычисление продолжается"
        elif ctx.phase is Phase.COMPLETED:
            controls = self._completed_controls()
            status = "Готово"
        else:
            controls = self._idle_controls()
            status = "Введите множества и нажмите «Начать»"

        emits[self.render_controls](controls)
        emits[self.render_status](StatusPresentation(status))
        emits[self.draw_completed]()

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Выполняется сброс"))

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](self._running_controls())
        emits[self.render_status](StatusPresentation("Работа завершена"))

    on_step_start = transition(
        source=idle,
        event=init_clicked,
        guard=step_request,
        actions=(remember, publish_start),
        target=step_ready,
    )
    on_auto_start = transition(
        source=idle,
        event=init_clicked,
        otherwise=True,
        actions=(remember, publish_start),
        target=continuous,
    )
    on_next = transition(
        source=step_ready,
        event=next_clicked,
        actions=(publish_next,),
        target=step_pending,
    )
    on_step_draw = transition(
        source=step_pending,
        event=draw,
        guard=completed_snapshot,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )
    on_step_continue = transition(
        source=step_pending,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_snapshot),
        target=step_ready,
    )
    on_auto_running_draw = transition(
        source=continuous,
        event=draw,
        guard=running_snapshot,
        actions=(apply_snapshot, publish_snapshot),
        target=continuous,
    )
    on_auto_completed_draw = transition(
        source=continuous,
        event=draw,
        otherwise=True,
        actions=(apply_snapshot, publish_snapshot),
        target=completed,
    )
    on_reset = transition(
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
    on_finish = transition(
        source=completed,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )
