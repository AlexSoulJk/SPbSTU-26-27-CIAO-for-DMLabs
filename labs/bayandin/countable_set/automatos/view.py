"""View-автомат алгоритма перечисления конечных подмножеств N."""

from __future__ import annotations

from dataclasses import dataclass, field

from ciao import (
    AutomatonContext,
    Emits,
    State,
    ViewAutomaton,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    ControlsPresentation,
    DataPresentation,
    SnapshotPhase,
    StatusPresentation,
    SubsetSnapshot,
)


def _format_subset(subset: tuple[int, ...]) -> str:
    return "∅" if not subset else "{" + ", ".join(map(str, subset)) + "}"


@dataclass
class ViewContext(AutomatonContext):
    """Кэш последних данных и истории сгенерированных подмножеств."""

    n: int = 0
    extracted: tuple[int, ...] | None = None
    current_subset: tuple[int, ...] | None = None
    queue: tuple[tuple[int, ...], ...] = ()
    history: list[tuple[int, ...]] = field(default_factory=list)
    step_count: int = 0
    phase: SnapshotPhase = SnapshotPhase.IDLE


class SubsetsView(ViewAutomaton[ViewContext]):
    """Преобразует события кнопок и снимки Controller в команды для Window."""

    idle = State(initial=True)
    ready = State()
    pending = State()
    reset_pending = State()
    final = State(final=True)

    @provided_command(external=True)
    def start_clicked(self) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command(external=True)
    def reset_clicked(self) -> None: ...

    @provided_command(external=True)
    def finish_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: SubsetSnapshot) -> None: ...

    @required_command
    def start(self) -> None: ...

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

    @action
    def apply_snapshot(self, ctx: ViewContext, snapshot: SubsetSnapshot) -> None:
        ctx.n = snapshot.n
        ctx.extracted = snapshot.extracted
        ctx.queue = snapshot.queue
        ctx.step_count = snapshot.step_count
        ctx.phase = snapshot.phase
        if snapshot.phase is SnapshotPhase.RUNNING:
            ctx.current_subset = snapshot.current_subset
            ctx.history.append(snapshot.current_subset)
        else:
            ctx.current_subset = None
            ctx.history.clear()

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        return DataPresentation(
            n=ctx.n,
            extracted=ctx.extracted,
            current_subset=ctx.current_subset,
            queue=ctx.queue,
            history=tuple(ctx.history),
            step_count=ctx.step_count,
        )

    @action(emits=(start, render_controls, render_status))
    def publish_start(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.start]()
        emits[self.render_controls](ControlsPresentation(False, False, False, False))
        emits[self.render_status](StatusPresentation("Инициализация генератора..."))

    @action(emits=(tick, render_controls, render_status))
    def publish_next(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.tick]()
        emits[self.render_controls](ControlsPresentation(False, False, False, False))
        emits[self.render_status](StatusPresentation("Выполняется шаг генерации..."))

    @action(emits=(render_data, render_controls, render_status, draw_completed))
    def publish_snapshot(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        if ctx.phase is SnapshotPhase.RUNNING:
            emits[self.render_controls](ControlsPresentation(False, True, True, True))
            subset_text = _format_subset(ctx.current_subset or ())
            status = f"Шаг {ctx.step_count}: сгенерировано подмножество {subset_text}"
        else:
            emits[self.render_controls](ControlsPresentation(True, False, False, True))
            status = "Генератор сброшен. Нажмите «Старт» для начала."
        emits[self.render_status](StatusPresentation(status))
        emits[self.draw_completed]()

    @action(emits=(reset, render_controls, render_status))
    def publish_reset(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.reset]()
        emits[self.render_controls](ControlsPresentation(False, False, False, False))
        emits[self.render_status](StatusPresentation("Выполняется сброс..."))

    @action(emits=(finish, render_controls, render_status))
    def publish_finish(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.finish]()
        emits[self.render_controls](ControlsPresentation(False, False, False, False))
        emits[self.render_status](StatusPresentation("Работа завершена."))

    on_start = transition(
        source=idle,
        event=start_clicked,
        actions=(publish_start,),
        target=pending,
    )
    on_next = transition(
        source=ready,
        event=next_clicked,
        actions=(publish_next,),
        target=pending,
    )
    on_draw = transition(
        source=pending,
        event=draw,
        actions=(apply_snapshot, publish_snapshot),
        target=ready,
    )
    on_reset = transition(
        source=ready,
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
    on_finish_from_idle = transition(
        source=idle,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )
    on_finish_from_ready = transition(
        source=ready,
        event=finish_clicked,
        actions=(publish_finish,),
        target=final,
    )


__all__ = ["SubsetsView", "ViewContext"]