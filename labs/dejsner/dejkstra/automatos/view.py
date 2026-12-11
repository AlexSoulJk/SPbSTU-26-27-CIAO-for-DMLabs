from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ViewAutomaton,
    Emits,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    CalculationMode,
    StartInput,
    GraphSnapshot,
    Controls,
    Completion,
    Status,
)


@dataclass
class ViewContext(AutomatonContext):
    mode: CalculationMode = (
        CalculationMode.RUN_TO_COMPLETION
    )

    frames: list = field(default_factory=list)

    current: GraphSnapshot | None = None

    view_ticks: int = 0
    finished: bool = False


class DijkstraView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)
    wait = State()
    show = State()
    paused = State()
    finished = State()

    @provided_command(external=True)
    def init_clicked(self, data: StartInput) -> None:
        pass

    @provided_command(external=True)
    def next_clicked(self) -> None:
        pass

    @provided_command(external=True)
    def reset_clicked(self) -> None:
        pass

    @provided_command
    def draw(self, frame: GraphSnapshot) -> None:
        pass

    @provided_command
    def tick(self) -> None:
        pass

    @provided_command
    def done(self, result: Completion) -> None:
        pass

    @required_command
    def start(self, data: StartInput) -> None:
        pass

    @required_command
    def ret_comp(self) -> None:
        pass

    @required_command
    def next_tick(self) -> None:
        pass

    @required_command
    def reset(self) -> None:
        pass

    @required_command(external=True)
    def render_graph(self, frame: GraphSnapshot) -> None:
        pass

    @required_command(external=True)
    def render_table(self, frame: GraphSnapshot) -> None:
        pass

    @required_command(external=True)
    def render_controls(self, controls: Controls) -> None:
        pass

    @required_command(external=True)
    def render_status(self, status: Status) -> None:
        pass

    @required_command(external=True)
    def clear_window(self) -> None:
        pass

    @guard
    def step_mode(self, ctx: ViewContext) -> bool:
        return ctx.mode == CalculationMode.STEP_BY_STEP

    @action(
        emits=(
            start,
            render_controls,
            render_status,
        )
    )
    def initialize(
        self,
        ctx: ViewContext,
        data: StartInput,
        emits: Emits,
    ) -> None:
        ctx.mode = data.mode

        ctx.frames.clear()
        ctx.current = None
        ctx.view_ticks = 0
        ctx.finished = False

        emits[self.render_controls](
            Controls(True, False)
        )

        emits[self.render_status](
            Status("Выполняется инициализация.")
        )

        emits[self.start](data)

    @action(emits=(render_graph, next_tick))
    def show_graph(
        self,
        ctx: ViewContext,
        frame: GraphSnapshot,
        emits: Emits,
    ) -> None:
        ctx.current = frame

        emits[self.render_graph](frame)
        emits[self.next_tick]()

    @action(
        emits=(
            render_table,
            render_controls,
            render_status,
        )
    )
    def show_step(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.view_ticks += 1

        frame = ctx.current
        ctx.frames.append(frame)

        if frame.u == 0:
            message = "Начальное состояние."
        else:
            message = f"Обработана вершина {frame.u}."

        emits[self.render_table](frame)

        emits[self.render_controls](
            Controls(True, True)
        )

        emits[self.render_status](
            Status(message)
        )

    @action(
        emits=(
            render_table,
            render_status,
            ret_comp,
        )
    )
    def show_auto(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.view_ticks += 1

        frame = ctx.current
        ctx.frames.append(frame)

        if frame.u == 0:
            message = "Начальное состояние."
        else:
            message = f"Обработана вершина {frame.u}."

        emits[self.render_table](frame)

        emits[self.render_status](
            Status(message)
        )

        emits[self.ret_comp]()

    @action(emits=(render_controls, ret_comp))
    def next_step(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_controls](
            Controls(True, False)
        )

        emits[self.ret_comp]()

    @action(emits=(render_controls, render_status))
    def complete(
        self,
        ctx: ViewContext,
        result: Completion,
        emits: Emits,
    ) -> None:
        ctx.finished = True

        ticks = result.ticks

        emits[self.render_controls](
            Controls(False, False)
        )

        emits[self.render_status](
            Status(
                f"Алгоритм завершён. "
                f"Controller: {ticks} | "
                f"View: {ctx.view_ticks} | "
                f"Всего: {ticks + ctx.view_ticks}"
            )
        )

    @action(
        emits=(
            reset,
            clear_window,
            render_controls,
            render_status,
        )
    )
    def clear(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.frames.clear()

        ctx.current = None
        ctx.view_ticks = 0
        ctx.finished = False

        emits[self.reset]()
        emits[self.clear_window]()

        emits[self.render_controls](
            Controls(False, False)
        )

        emits[self.render_status](
            Status("Введите данные графа.")
        )

    t_init = transition(
        source=idle,
        event=init_clicked,
        target=wait,
        actions=(initialize,),
    )

    t_draw = transition(
        source=wait,
        event=draw,
        target=show,
        actions=(show_graph,),
    )

    t_show_step = transition(
        source=show,
        event=tick,
        target=paused,
        guard=step_mode,
        actions=(show_step,),
    )

    t_show_auto = transition(
        source=show,
        event=tick,
        target=wait,
        otherwise=True,
        actions=(show_auto,),
    )

    t_next = transition(
        source=paused,
        event=next_clicked,
        target=wait,
        actions=(next_step,),
    )

    t_done = transition(
        source=wait,
        event=done,
        target=finished,
        actions=(complete,),
    )

    t_reset_idle = transition(
        source=idle,
        event=reset_clicked,
        target=idle,
        actions=(clear,),
    )

    t_reset_paused = transition(
        source=paused,
        event=reset_clicked,
        target=idle,
        actions=(clear,),
    )

    t_reset_finished = transition(
        source=finished,
        event=reset_clicked,
        target=idle,
        actions=(clear,),
    )