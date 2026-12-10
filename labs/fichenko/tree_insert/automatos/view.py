from __future__ import annotations

from dataclasses import dataclass, field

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
    StartInput,
    StatusPresentation,
    TreeSnapshot,
)
from ..tree import descents


@dataclass
class ViewContext(AutomatonContext):
    """Показанные данные: история снимков, ключ a, режим и число снимков."""

    history: list[TreeSnapshot] = field(default_factory=list)
    key: int = 0
    mode: CalculationMode = CalculationMode.STEP_BY_STEP
    total: int = 0


def _is_descent(prev: TreeSnapshot, snap: TreeSnapshot) -> bool:
    """Снимок после спуска p := p.l / p := p.r: дерево то же, p сдвинулся."""

    return snap.tree == prev.tree and snap.p != prev.p


def _caption(history: list[TreeSnapshot], key: int) -> str:
    """Пояснение шага по двум последним снимкам."""

    snap = history[-1]
    if len(history) == 1:
        if snap.p is None:
            return f"Начало: дерево пусто, вставляем a = {key}"
        return f"Начало: вставляем a = {key}, p := T (корень {snap.p})"
    prev = history[-2]
    if snap.tree != prev.tree:
        if prev.tree is None:
            return f"Дерево пусто: создан корень {key}"
        side, sign = ("слева", "<") if key < snap.p else ("справа", ">")
        return f"a = {key} {sign} {snap.p}, ссылка пуста: узел {key} добавлен {side} от p"
    if snap.p != prev.p:
        link, sign = ("p.l", "<") if key < prev.p else ("p.r", ">")
        return f"a = {key} {sign} {prev.p}: p := {link}, теперь p = {snap.p}"
    return f"a = {key} = p.i: такой ключ уже есть, дерево не изменилось"


class TreeView(ViewAutomaton[ViewContext]):
    """Маршрутизирует намерения Window и формирует presentation-DTO."""

    idle = State(initial=True)
    running = State()
    ready = State()
    completed = State()

    @provided_command(external=True)
    def init_clicked(self, request: StartInput) -> None: ...

    @provided_command(external=True)
    def next_clicked(self) -> None: ...

    @provided_command
    def draw(self, snapshot: TreeSnapshot) -> None: ...

    @required_command
    def start(self, request: StartInput) -> None: ...

    @required_command
    def ret_comp(self) -> None: ...

    @required_command
    def reset(self) -> None: ...

    @required_command(external=True)
    def render_data(self, presentation: DataPresentation) -> None: ...

    @required_command(external=True)
    def render_controls(self, presentation: ControlsPresentation) -> None: ...

    @required_command(external=True)
    def render_status(self, presentation: StatusPresentation) -> None: ...

    @guard(text="спуск: дерево то же, p сдвинулся и режим «До конца»")
    def run_snapshot(self, ctx: ViewContext, snapshot: TreeSnapshot) -> bool:
        return (
            ctx.mode is CalculationMode.RUN_TO_COMPLETION
            and _is_descent(ctx.history[-1], snapshot)
        )

    @guard(text="спуск: дерево то же, p сдвинулся и режим «Пошагово»")
    def descent_snapshot(self, ctx: ViewContext, snapshot: TreeSnapshot) -> bool:
        return (
            ctx.mode is CalculationMode.STEP_BY_STEP
            and _is_descent(ctx.history[-1], snapshot)
        )

    @action(text="запомнить a и режим, история := [начальный снимок]")
    def remember_start(self, ctx: ViewContext, request: StartInput) -> None:
        root = request.tree[0] if request.tree is not None else None
        ctx.history = [TreeSnapshot(request.tree, root)]
        ctx.key = request.key
        ctx.mode = request.mode
        ctx.total = descents(request.tree, request.key) + 2

    @action(text="добавить снимок в историю")
    def record_snapshot(self, ctx: ViewContext, snapshot: TreeSnapshot) -> None:
        ctx.history.append(snapshot)

    @staticmethod
    def _data(ctx: ViewContext) -> DataPresentation:
        snap = ctx.history[-1]
        created = len(ctx.history) > 1 and snap.tree != ctx.history[-2].tree
        return DataPresentation(
            tree=snap.tree,
            key=ctx.key,
            p=snap.p,
            new_key=ctx.key if created else None,
            visited=frozenset(s.p for s in ctx.history if s.p is not None),
        )

    @staticmethod
    def _status(ctx: ViewContext) -> StatusPresentation:
        return StatusPresentation(
            f"Шаг {len(ctx.history)} из {ctx.total}   |   "
            f"{_caption(ctx.history, ctx.key)}"
        )

    @staticmethod
    def _busy_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=False, next_enabled=False, inputs_enabled=False
        )

    @staticmethod
    def _ready_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=True, next_enabled=True, inputs_enabled=False
        )

    @staticmethod
    def _completed_controls(ctx: ViewContext) -> ControlsPresentation:
        return ControlsPresentation(
            init_enabled=True, next_enabled=False, inputs_enabled=True
        )

    @action(emits=(start, render_data, render_controls, render_status))
    def publish_start(
        self, ctx: ViewContext, request: StartInput, emits: Emits
    ) -> None:
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(reset, start, render_data, render_controls, render_status))
    def publish_restart(
        self, ctx: ViewContext, request: StartInput, emits: Emits
    ) -> None:
        emits[self.reset]()
        emits[self.start](request)
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._busy_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(ret_comp, render_controls))
    def publish_continue(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()
        emits[self.render_controls](self._busy_controls(ctx))

    @action(emits=(ret_comp,))
    def publish_resume(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.ret_comp]()

    @action(emits=(render_data, render_controls, render_status))
    def publish_ready_view(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._ready_controls(ctx))
        emits[self.render_status](self._status(ctx))

    @action(emits=(render_data, render_controls, render_status))
    def publish_completed_view(self, ctx: ViewContext, emits: Emits) -> None:
        emits[self.render_data](self._data(ctx))
        emits[self.render_controls](self._completed_controls(ctx))
        emits[self.render_status](self._status(ctx))

    on_idle_init = transition(
        source=idle,
        event=init_clicked,
        actions=(remember_start, publish_start),
        target=running,
    )

    on_draw_run = transition(
        source=running,
        event=draw,
        guard=run_snapshot,
        actions=(record_snapshot, publish_resume),
        target=running,
    )
    on_draw_show = transition(
        source=running,
        event=draw,
        guard=descent_snapshot,
        actions=(record_snapshot, publish_ready_view),
        target=ready,
    )
    on_draw_final = transition(
        source=running,
        event=draw,
        otherwise=True,
        actions=(record_snapshot, publish_completed_view),
        target=completed,
    )
    on_running_next = transition(source=running, event=next_clicked, target=running)
    on_running_init = transition(source=running, event=init_clicked, target=running)

    on_ready_next = transition(
        source=ready,
        event=next_clicked,
        actions=(publish_continue,),
        target=running,
    )
    on_ready_init = transition(
        source=ready,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )

    on_done_next = transition(source=completed, event=next_clicked, target=completed)
    on_done_init = transition(
        source=completed,
        event=init_clicked,
        actions=(remember_start, publish_restart),
        target=running,
    )


__all__ = ["TreeView", "ViewContext"]
