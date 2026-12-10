"""Controller алгоритма перечисления конечных подмножеств N."""

from __future__ import annotations

from collections import deque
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

from ..contracts import SnapshotPhase, SubsetSnapshot


@dataclass
class SubsetsContext(AutomatonContext):

    n: int = 0
    queue: deque[tuple[int, ...]] = field(default_factory=deque)
    extracted: tuple[int, ...] | None = None
    current_subset: tuple[int, ...] = ()
    step_count: int = 0
    pending_phase: SnapshotPhase = SnapshotPhase.IDLE


class SubsetsController(ControllerAutomaton[SubsetsContext]):

    idle = State(initial=True)
    ready = State()
    publishing = State()
    done = State(final=True)

    @provided_command
    def start(self) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def draw_completed(self) -> None: ...

    @required_command(text="публикует снимок очереди и текущего подмножества")
    def draw(self, snapshot: SubsetSnapshot) -> None: ...

    @guard(text="в голове очереди пустое множество")
    def front_is_empty(self, ctx: SubsetsContext) -> bool:
        return bool(ctx.queue) and len(ctx.queue[0]) == 0

    @guard(text="ожидается продолжение генерации")
    def pending_running(self, ctx: SubsetsContext) -> bool:
        return ctx.pending_phase is SnapshotPhase.RUNNING

    @action(text="n := 0; Q := [∅]; S := ∅")
    def initialize(self, ctx: SubsetsContext) -> None:
        ctx.n = 0
        ctx.queue = deque([()])
        ctx.extracted = None
        ctx.current_subset = ()
        ctx.step_count = 0
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action(text="S := Q.pop(); n := n + 1; Q.push(S); S := S + n; Q.push(S)")
    def step_empty(self, ctx: SubsetsContext) -> None:
        extracted = ctx.queue.popleft()
        ctx.extracted = extracted
        ctx.n += 1
        ctx.queue.append(extracted)
        new_subset = extracted + (ctx.n,)
        ctx.current_subset = new_subset
        ctx.queue.append(new_subset)
        ctx.step_count += 1
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action(text="S := Q.pop(); Q.push(S); S := S + n; Q.push(S)")
    def step_non_empty(self, ctx: SubsetsContext) -> None:
        extracted = ctx.queue.popleft()
        ctx.extracted = extracted
        ctx.queue.append(extracted)
        new_subset = extracted + (ctx.n,)
        ctx.current_subset = new_subset
        ctx.queue.append(new_subset)
        ctx.step_count += 1
        ctx.pending_phase = SnapshotPhase.RUNNING

    @action(text="сброс состояния генератора")
    def reset_progress(self, ctx: SubsetsContext) -> None:
        ctx.n = 0
        ctx.queue.clear()
        ctx.extracted = None
        ctx.current_subset = ()
        ctx.step_count = 0
        ctx.pending_phase = SnapshotPhase.IDLE

    @action(emit=draw)
    def publish_snapshot(self, ctx: SubsetsContext, emit: Emit) -> None:
        emit(
            SubsetSnapshot(
                n=ctx.n,
                extracted=ctx.extracted,
                current_subset=ctx.current_subset,
                queue=tuple(ctx.queue),
                step_count=ctx.step_count,
                phase=ctx.pending_phase,
            )
        )

    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, publish_snapshot),
        target=publishing,
    )
    on_tick_empty = transition(
        source=ready,
        event=tick,
        guard=front_is_empty,
        actions=(step_empty, publish_snapshot),
        target=publishing,
    )
    on_tick_non_empty = transition(
        source=ready,
        event=tick,
        otherwise=True,
        actions=(step_non_empty, publish_snapshot),
        target=publishing,
    )
    on_running_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        guard=pending_running,
        target=ready,
    )
    on_idle_draw_completed = transition(
        source=publishing,
        event=draw_completed,
        otherwise=True,
        target=idle,
    )
    on_reset = transition(
        source=ready,
        event=reset,
        actions=(reset_progress, publish_snapshot),
        target=publishing,
    )
    on_finish_from_idle = transition(source=idle, event=finish, target=done)
    on_finish_from_ready = transition(source=ready, event=finish, target=done)


__all__ = ["SubsetsContext", "SubsetsController"]