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
    BinarySnapshot,
    Controls,
    Completion,
)


@dataclass
class ViewContext(AutomatonContext):
    mode: CalculationMode = (
        CalculationMode.RUN_TO_COMPLETION
    )

    frames: list = field(default_factory=list)

    current: BinarySnapshot | None = None

    result: Completion | None = None

    view_ticks: int = 0
    finished: bool = False


class BinaryView(ViewAutomaton[ViewContext]):
    idle = State(initial=True)

    wait = State()
    s_digit = State()
    s_result = State()

    paused = State()
    finished = State()

    # ---------- Provided commands ----------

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
    def draw(self, frame: BinarySnapshot) -> None:
        pass

    @provided_command
    def tick(self) -> None:
        pass

    @provided_command
    def done(self, result: Completion) -> None:
        pass

    # ---------- Required commands ----------

    @required_command
    def start(self, data: StartInput) -> None:
        pass

    @required_command
    def next_tick(self) -> None:
        pass

    @required_command
    def ret_comp(self) -> None:
        pass

    @required_command
    def reset(self) -> None:
        pass

    @required_command(external=True)
    def render_initial(self, data: StartInput) -> None:
        pass

    @required_command(external=True)
    def render_digit(self, frame: BinarySnapshot) -> None:
        pass

    @required_command(external=True)
    def render_result(self, frame: BinarySnapshot) -> None:
        pass

    @required_command(external=True)
    def render_controls(self, controls: Controls) -> None:
        pass

    @required_command(external=True)
    def render_completion(self, result: Completion) -> None:
        pass

    @required_command(external=True)
    def clear_window(self) -> None:
        pass

    # ---------- Guards ----------

    @guard
    def step_mode(self, ctx: ViewContext) -> bool:
        return ctx.mode == CalculationMode.STEP_BY_STEP

    # ---------- Actions ----------

    @action(
        emits=(
            start,
            render_initial,
            render_controls,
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
        ctx.result = None

        ctx.view_ticks = 0
        ctx.finished = False

        emits[self.render_initial](data)

        emits[self.render_controls](
            Controls(True, False)
        )

        emits[self.start](data)

    @action(emits=(next_tick,))
    def receive_frame(
        self,
        ctx: ViewContext,
        frame: BinarySnapshot,
        emits: Emits,
    ) -> None:
        ctx.current = frame

        emits[self.next_tick]()

    @action(
        emits=(
            render_digit,
            next_tick,
        )
    )
    def show_digit(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.view_ticks += 1

        emits[self.render_digit](ctx.current)

        emits[self.next_tick]()

    @action(
        emits=(
            render_result,
            render_controls,
        )
    )
    def show_step(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.view_ticks += 1

        ctx.frames.append(ctx.current)

        emits[self.render_result](ctx.current)

        emits[self.render_controls](
            Controls(True, True)
        )

    @action(
        emits=(
            render_result,
            ret_comp,
        )
    )
    def show_auto(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.view_ticks += 1

        ctx.frames.append(ctx.current)

        emits[self.render_result](ctx.current)

        emits[self.ret_comp]()

    @action(
        emits=(
            render_controls,
            ret_comp,
        )
    )
    def next_step(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_controls](
            Controls(True, False)
        )

        emits[self.ret_comp]()

    @action(
        emits=(
            render_completion,
            render_controls,
        )
    )
    def complete(
        self,
        ctx: ViewContext,
        result: Completion,
        emits: Emits,
    ) -> None:
        ctx.finished = True
        ctx.result = result

        emits[self.render_completion](result)

        emits[self.render_controls](
            Controls(False, False)
        )

    @action(
        emits=(
            reset,
            clear_window,
            render_controls,
        )
    )
    def clear(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        ctx.frames.clear()

        ctx.current = None
        ctx.result = None

        ctx.view_ticks = 0
        ctx.finished = False

        emits[self.reset]()

        emits[self.clear_window]()

        emits[self.render_controls](
            Controls(False, False)
        )

    # ---------- Transitions ----------

    t_init = transition(
        source=idle,
        event=init_clicked,
        target=wait,
        actions=(initialize,),
    )

    t_draw = transition(
        source=wait,
        event=draw,
        target=s_digit,
        actions=(receive_frame,),
    )

    t_digit = transition(
        source=s_digit,
        event=tick,
        target=s_result,
        actions=(show_digit,),
    )

    t_result_step = transition(
        source=s_result,
        event=tick,
        target=paused,
        guard=step_mode,
        actions=(show_step,),
    )

    t_result_auto = transition(
        source=s_result,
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