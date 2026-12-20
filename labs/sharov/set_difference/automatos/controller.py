"""Controller автомата разности множеств."""

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ControllerAutomaton,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import Mode, Phase, Snapshot, StartInput


@dataclass
class DifferenceContext(AutomatonContext):
    a: list[int] = field(default_factory=list)
    b: list[int] = field(default_factory=list)
    i: int = 0
    j: int = 0
    last_i: int | None = None
    last_j: int | None = None
    result: list[int] = field(default_factory=list)
    comparisons: int = 0
    matched: bool = False
    mode: Mode = Mode.STEP_BY_STEP
    phase: Phase = Phase.IDLE


class DifferenceController(ControllerAutomaton[DifferenceContext]):
    idle = State(initial=True)
    running_step = State()
    running_all = State()
    publishing = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command
    def draw(self, snapshot: Snapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard(text="пошаговый режим")
    def step_mode(self, ctx: DifferenceContext, request: StartInput) -> bool:
        return request.mode is Mode.STEP_BY_STEP

    @guard(text="есть текущая пара")
    def can_compare(self, ctx: DifferenceContext) -> bool:
        return ctx.i < len(ctx.a) and ctx.j < len(ctx.b)

    @guard(text="пошаговое вычисление продолжается")
    def step_running(self, ctx: DifferenceContext) -> bool:
        return ctx.phase is Phase.RUNNING and ctx.mode is Mode.STEP_BY_STEP

    @guard(text="автоматическое вычисление продолжается")
    def auto_running(self, ctx: DifferenceContext) -> bool:
        return ctx.phase is Phase.RUNNING and ctx.mode is Mode.RUN_TO_COMPLETION

    @guard(text="вычисление завершено")
    def is_completed(self, ctx: DifferenceContext) -> bool:
        return ctx.phase is Phase.COMPLETED

    @guard(text="автомат сброшен")
    def is_idle(self, ctx: DifferenceContext) -> bool:
        return ctx.phase is Phase.IDLE

    @action
    def initialize(self, ctx: DifferenceContext, request: StartInput) -> None:
        ctx.a = list(request.a)
        ctx.b = list(request.b)
        ctx.i = 0
        ctx.j = 0
        ctx.last_i = None
        ctx.last_j = None
        ctx.result.clear()
        ctx.comparisons = 0
        ctx.matched = False
        ctx.mode = request.mode

        if not ctx.b:
            ctx.result.extend(ctx.a)

        ctx.phase = Phase.RUNNING if ctx.a and ctx.b else Phase.COMPLETED

    @action(text="Для каждого x из A проверить B; добавить S(x), только если совпадений нет")
    def compare(self, ctx: DifferenceContext) -> None:
        ctx.last_i = ctx.i
        ctx.last_j = ctx.j
        x = ctx.a[ctx.i]
        y = ctx.b[ctx.j]
        ctx.matched = x == y
        ctx.comparisons += 1

        if ctx.matched:
            ctx.i += 1
            ctx.j = 0
        else:
            ctx.j += 1
            if ctx.j >= len(ctx.b):
                ctx.result.append(x)
                ctx.i += 1
                ctx.j = 0

        if ctx.i >= len(ctx.a):
            ctx.phase = Phase.COMPLETED

    @action
    def mark_completed(self, ctx: DifferenceContext) -> None:
        ctx.phase = Phase.COMPLETED

    @action(emit=draw)
    def publish(self, ctx: DifferenceContext, emit: Emit) -> None:
        emit(
            Snapshot(
                tuple(ctx.a),
                tuple(ctx.b),
                ctx.i,
                ctx.j,
                ctx.last_i,
                ctx.last_j,
                tuple(ctx.result),
                ctx.comparisons,
                ctx.matched,
                ctx.phase,
            )
        )

    @action(emit=continue_run)
    def schedule(self, ctx: DifferenceContext, emit: Emit) -> None:
        emit()

    @action
    def reset_progress(self, ctx: DifferenceContext) -> None:
        ctx.i = 0
        ctx.j = 0
        ctx.comparisons = 0
        ctx.last_i = None
        ctx.last_j = None
        ctx.result.clear()
        ctx.matched = False
        ctx.phase = Phase.IDLE

    on_step_start = transition(
        source=idle,
        event=start,
        guard=step_mode,
        actions=(initialize,),
        target=running_step,
    )
    on_auto_start = transition(
        source=idle,
        event=start,
        otherwise=True,
        actions=(initialize, schedule),
        target=running_all,
    )
    on_step = transition(
        source=running_step,
        event=tick,
        guard=can_compare,
        actions=(compare, publish),
        target=publishing,
    )
    on_step_end = transition(
        source=running_step,
        event=tick,
        otherwise=True,
        actions=(mark_completed, publish),
        target=publishing,
    )
    on_auto = transition(
        source=running_all,
        event=tick,
        guard=can_compare,
        actions=(compare, publish),
        target=publishing,
    )
    on_auto_end = transition(
        source=running_all,
        event=tick,
        otherwise=True,
        actions=(mark_completed, publish),
        target=publishing,
    )
    on_running_draw = transition(
        source=publishing,
        event=draw_completed,
        guard=step_running,
        target=running_step,
    )
    on_auto_draw = transition(
        source=publishing,
        event=draw_completed,
        guard=auto_running,
        actions=(schedule,),
        target=running_all,
    )
    on_completed_draw = transition(
        source=publishing,
        event=draw_completed,
        guard=is_completed,
        target=completed,
    )
    on_idle_draw = transition(
        source=publishing,
        event=draw_completed,
        guard=is_idle,
        target=idle,
    )
    on_draw_fallback = transition(
        source=publishing,
        event=draw_completed,
        otherwise=True,
        target=completed,
    )
    on_reset = transition(
        source=completed,
        event=reset,
        actions=(reset_progress, publish),
        target=publishing,
    )
    on_finish = transition(source=completed, event=finish, target=done)
