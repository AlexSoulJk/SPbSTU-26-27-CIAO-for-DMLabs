"""Controller автомат BooleanEval."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from ciao import (
    Automaton,
    AutomatonContext,
    Emit,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import Node, SnapshotPhase, StartInput, TreeSnapshot


@dataclass
class ControllerContext(AutomatonContext):
    T: Optional[Node] = None
    p: Optional[Node] = None
    x: List[int] = field(default_factory=list)
    result: int = 0
    auto_run: bool = False
    path: str = ""
    phase: SnapshotPhase = SnapshotPhase.IDLE
    ticks: int = 0


class Controller(Automaton[ControllerContext]):
    s_start = State(initial=True)
    s_ready = State()
    s_wait = State()
    s_finish = State()

    @provided_command
    def start(self, input: StartInput) -> None: ...

    @provided_command
    def start_auto(self, input: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def tick_req(self) -> None: ...

    @required_command
    def draw(self, snapshot: TreeSnapshot) -> None: ...

    @guard
    def is_leaf(self, ctx: ControllerContext) -> bool:
        return ctx.p is not None and ctx.p.l is None and ctx.p.r is None

    @guard
    def take_right(self, ctx: ControllerContext) -> bool:
        if ctx.p is None or ctx.p.l is None or ctx.p.r is None:
            return False
        v = ctx.p.v
        if v < 0 or v >= len(ctx.x):
            return False
        return ctx.x[v] == 1

    @guard
    def phase_running(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.RUNNING

    @guard
    def phase_completed(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.COMPLETED

    @guard
    def phase_idle(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.IDLE

    @action
    def init_step(self, ctx: ControllerContext, input: StartInput) -> None:
        ctx.T = input.tree
        ctx.x = list(input.xs)
        ctx.p = input.tree
        ctx.path = ""
        ctx.auto_run = False
        ctx.phase = SnapshotPhase.RUNNING
        ctx.ticks = 0

    @action
    def init_auto(self, ctx: ControllerContext, input: StartInput) -> None:
        ctx.T = input.tree
        ctx.x = list(input.xs)
        ctx.p = input.tree
        ctx.path = ""
        ctx.auto_run = True
        ctx.phase = SnapshotPhase.RUNNING
        ctx.ticks = 0

    @action
    def increment_ticks(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1

    @action
    def update_result(self, ctx: ControllerContext) -> None:
        if ctx.p is not None:
            ctx.result = ctx.p.i

    @action
    def mark_completed(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.COMPLETED

    @action
    def mark_idle(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.IDLE

    @action
    def move_right(self, ctx: ControllerContext) -> None:
        if ctx.p is not None:
            ctx.p = ctx.p.r
            ctx.path += "R"

    @action
    def move_left(self, ctx: ControllerContext) -> None:
        if ctx.p is not None:
            ctx.p = ctx.p.l
            ctx.path += "L"

    @action
    def reset_state(self, ctx: ControllerContext) -> None:
        ctx.p = ctx.T
        ctx.path = ""
        ctx.result = 0
        ctx.auto_run = False
        ctx.ticks = 0

    @action(emit=draw)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(TreeSnapshot(
            T=ctx.T,
            path=ctx.path,
            phase=ctx.phase,
            result=ctx.result if ctx.phase is SnapshotPhase.COMPLETED else None,
            ticks=ctx.ticks,
        ))

    @action(emit=tick_req)
    def emit_tick_if_auto(self, ctx: ControllerContext, emit: Emit) -> None:
        if ctx.auto_run:
            emit()

    t_start = transition(source=s_start, event=start, actions=(init_step, emit_draw), target=s_wait)
    t_start_from_finish = transition(source=s_finish, event=start, actions=(init_step, emit_draw), target=s_wait)
    t_start_auto = transition(source=s_start, event=start_auto, actions=(init_auto, emit_draw), target=s_wait)
    t_start_auto_from_finish = transition(source=s_finish, event=start_auto, actions=(init_auto, emit_draw), target=s_wait)
    t_leaf = transition(source=s_ready, event=tick, guard=is_leaf, actions=(increment_ticks, update_result, mark_completed, emit_draw), target=s_wait)
    t_right = transition(source=s_ready, event=tick, guard=take_right, actions=(increment_ticks, move_right, emit_draw), target=s_wait)
    t_left = transition(source=s_ready, event=tick, otherwise=True, actions=(increment_ticks, move_left, emit_draw), target=s_wait)
    t_wait_running = transition(source=s_wait, event=ret_comp, guard=phase_running, actions=(emit_tick_if_auto,), target=s_ready)
    t_wait_completed = transition(source=s_wait, event=ret_comp, guard=phase_completed, target=s_finish)
    t_wait_idle = transition(source=s_wait, event=ret_comp, guard=phase_idle, target=s_start)
    t_wait_otherwise = transition(source=s_wait, event=ret_comp, otherwise=True, target=s_start)
    t_reset_ready = transition(source=s_ready, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_wait = transition(source=s_wait, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_finish = transition(source=s_finish, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)


__all__ = ["Controller", "ControllerContext"]