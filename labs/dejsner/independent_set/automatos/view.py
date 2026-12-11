# -*- coding: utf-8 -*-

from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    ViewAutomaton,
    Emit,
    Emits,
    State,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    CalculationMode,
    StartInput,
    GraphSnapshot,
    DataPresentation,
    ControlsPresentation,
    StatusPresentation,
)


@dataclass
class ViewContext(AutomatonContext):
    snapshot: GraphSnapshot | None = None

    frames: list[GraphSnapshot] = field(
        default_factory=list
    )

    tick_count: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP


class View(ViewAutomaton[ViewContext]):

    idle = State(initial=True)
    graph = State()
    degrees = State()

    # External input commands

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    # Internal input commands

    @provided_command
    def draw(self, snapshot: GraphSnapshot) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    # Internal output commands

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def next_step(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command
    def next_tick(self) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    # External output commands

    @required_command(external=True)
    def render_graph(
        self,
        presentation: DataPresentation,
    ) -> None: ...

    @required_command(external=True)
    def render_degrees(
        self,
        presentation: DataPresentation,
    ) -> None: ...

    @required_command(external=True)
    def render_status(
        self,
        presentation: StatusPresentation,
    ) -> None: ...

    @required_command(external=True)
    def render_controls(
        self,
        presentation: ControlsPresentation,
    ) -> None: ...

    # Data preparation

    @staticmethod
    def make_data(ctx: ViewContext) -> DataPresentation:

        snapshot = ctx.snapshot

        return DataPresentation(
            A=snapshot.A,
            L=snapshot.L,
            D=snapshot.D,
            X=snapshot.X,
            u=snapshot.u,
            res=snapshot.res,
            s=snapshot.s,
            tick_count=snapshot.tick_count,
            view_tick_count=snapshot.view_tick_count,
        )

    @action
    def save_snapshot(
        self,
        ctx: ViewContext,
        snapshot: GraphSnapshot,
    ) -> None:

        ctx.snapshot = snapshot
        ctx.frames.append(snapshot)

    @action
    def count_tick(self, ctx: ViewContext) -> None:
        ctx.tick_count += 1

    # User commands

    @action(emits=(start, render_controls))
    def publish_start(
        self,
        ctx: ViewContext,
        request: StartInput,
        emits: Emits,
    ) -> None:

        ctx.frames.clear()
        ctx.tick_count = 0
        ctx.mode = request.mode

        emits[self.render_controls](
            ControlsPresentation(
                False, False, False,
                False, False, False,
            )
        )

        emits[self.start](request)

    @action(emits=(next_step, render_controls))
    def publish_next(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:
        emits[self.render_controls](
            ControlsPresentation(False, False, True, False, False, False)
        )
        emits[self.next_step]()

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:

        ctx.snapshot = None
        ctx.frames.clear()
        ctx.tick_count = 0

        emits[self.reset]()

        emits[self.render_controls](
            ControlsPresentation(
                True, True, False,
                False, False, False,
            )
        )

        emits[self.render_status](
            StatusPresentation(
                "Введите граф и нажмите Начать."
            )
        )

    # Drawing

    @action(emit=next_tick)
    def schedule_tick(
        self,
        ctx: ViewContext,
        emit: Emit,
    ) -> None:
        emit()

    @action(emit=render_graph)
    def draw_graph(
        self,
        ctx: ViewContext,
        emit: Emit,
    ) -> None:
        emit(self.make_data(ctx))

    @action(emit=render_degrees)
    def draw_degrees(
        self,
        ctx: ViewContext,
        emit: Emit,
    ) -> None:
        emit(self.make_data(ctx))

    @action(emits=(render_status, render_controls, ret_comp))
    def draw_status(
        self,
        ctx: ViewContext,
        emits: Emits,
    ) -> None:

        snapshot = ctx.snapshot

        if snapshot.res == 0:
            text = "Исходный граф."

        elif snapshot.res == 1:
            text = (
                f"Выбрана вершина {snapshot.u} "
                "минимальной степени."
            )

        elif snapshot.res == 2:
            text = (
                f"Вершина {snapshot.u} "
                "и ее соседи удалены."
            )

        else:
            text = (
                "Алгоритм завершен. "
                "Независимое множество построено."
            )

        completed = snapshot.res == 3
        paused = ctx.mode == CalculationMode.STEP_BY_STEP and not completed

        emits[self.render_status](
            StatusPresentation(text)
        )

        emits[self.render_controls](
            ControlsPresentation(
                show_init=False,
                mode_enabled=False,
                show_next=not completed,
                next_enabled=paused,
                show_reset=completed or paused,
                show_finish=False,
            )
        )

        emits[self.ret_comp]()

    # Transitions

    on_start = transition(
        source=idle,
        event=init_clicked,
        actions=(publish_start,),
        target=idle,
    )

    on_next = transition(
        source=idle,
        event=next_clicked,
        actions=(publish_next,),
        target=idle,
    )

    on_reset = transition(
        source=idle,
        event=reset_clicked,
        actions=(publish_reset,),
        target=idle,
    )

    on_draw = transition(
        source=idle,
        event=draw,
        actions=(
            save_snapshot,
            draw_graph,
            schedule_tick,
        ),
        target=graph,
    )

    on_graph = transition(
        source=graph,
        event=tick,
        actions=(
            count_tick,
            draw_degrees,
            schedule_tick,
        ),
        target=degrees,
    )

    on_degrees = transition(
        source=degrees,
        event=tick,
        actions=(
            count_tick,
            draw_status,
        ),
        target=idle,
    )


__all__ = ["ViewContext", "View"]
