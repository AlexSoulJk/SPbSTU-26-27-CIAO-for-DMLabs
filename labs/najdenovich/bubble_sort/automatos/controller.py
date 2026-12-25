"""Controller автомат BubbleSort."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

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

from ..contracts import ArraySnapshot, SnapshotPhase, StartInput


@dataclass
class ControllerContext(AutomatonContext):
    A: List[int] = field(default_factory=list)
    n: int = 0
    i: int = 0
    j: int = 0
    temp: int = 0
    auto: bool = False
    ticks: int = 0
    phase: SnapshotPhase = SnapshotPhase.IDLE


class Controller(Automaton[ControllerContext]):
    s_start = State(initial=True)
    s_check_outer = State()
    s_check_inner = State()
    s_compare = State()
    s_wait = State()
    s_finish = State()

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def start_auto(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @required_command
    def tick_req(self) -> None: ...

    @required_command
    def draw(self, snapshot: ArraySnapshot) -> None: ...

    @guard
    def can_continue_outer(self, ctx: ControllerContext) -> bool:
        return ctx.i < ctx.n - 1

    @guard
    def can_continue_inner(self, ctx: ControllerContext) -> bool:
        return ctx.j < ctx.n - ctx.i - 1

    @guard
    def need_swap(self, ctx: ControllerContext) -> bool:
        return ctx.A[ctx.j] > ctx.A[ctx.j + 1]

    @guard
    def phase_is_running(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.RUNNING

    @guard
    def phase_is_completed(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.COMPLETED

    @guard
    def phase_is_idle(self, ctx: ControllerContext) -> bool:
        return ctx.phase is SnapshotPhase.IDLE

    @action
    def inc_tick(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1

    @action
    def init_step(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.A = list(request.A)
        ctx.n = len(ctx.A)
        ctx.i = 0
        ctx.j = 0
        ctx.auto = False
        ctx.ticks = 0
        ctx.phase = SnapshotPhase.RUNNING

    @action
    def init_auto(self, ctx: ControllerContext, request: StartInput) -> None:
        ctx.A = list(request.A)
        ctx.n = len(ctx.A)
        ctx.i = 0
        ctx.j = 0
        ctx.auto = True
        ctx.ticks = 0
        ctx.phase = SnapshotPhase.RUNNING

    @action
    def mark_completed(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.COMPLETED
        ctx.j = -1

    @action
    def mark_idle(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.IDLE

    @action
    def reset_state(self, ctx: ControllerContext) -> None:
        ctx.A = []
        ctx.n = 0
        ctx.i = 0
        ctx.j = 0
        ctx.auto = False
        ctx.ticks = 0

    @action
    def reset_j(self, ctx: ControllerContext) -> None:
        ctx.j = 0

    @action
    def inc_i(self, ctx: ControllerContext) -> None:
        ctx.i += 1

    @action
    def inc_j(self, ctx: ControllerContext) -> None:
        ctx.j += 1

    @action
    def swap_and_inc_j(self, ctx: ControllerContext) -> None:
        ctx.temp = ctx.A[ctx.j]
        ctx.A[ctx.j] = ctx.A[ctx.j + 1]
        ctx.A[ctx.j + 1] = ctx.temp
        ctx.j += 1

    @action(emit=tick_req)
    def emit_tick_always(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    @action(emit=tick_req)
    def emit_tick_if_auto(self, ctx: ControllerContext, emit: Emit) -> None:
        if ctx.auto:
            emit()

    @action(emit=draw)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(ArraySnapshot(
            A=tuple(ctx.A),
            i=ctx.i,
            j=ctx.j,
            phase=ctx.phase,
            ticks=ctx.ticks,
        ))

    t_start = transition(source=s_start, event=start, actions=(init_step, emit_draw), target=s_wait)
    t_start_from_finish = transition(source=s_finish, event=start, actions=(init_step, emit_draw), target=s_wait)
    t_start_auto = transition(source=s_start, event=start_auto, actions=(init_auto, emit_draw), target=s_wait)
    t_start_auto_from_finish = transition(source=s_finish, event=start_auto, actions=(init_auto, emit_draw), target=s_wait)
    t_outer_continue = transition(source=s_check_outer, event=tick, guard=can_continue_outer, actions=(inc_tick, reset_j, emit_tick_always), target=s_check_inner)
    t_outer_done = transition(source=s_check_outer, event=tick, otherwise=True, actions=(inc_tick, mark_completed, emit_draw), target=s_wait)
    t_inner_continue = transition(source=s_check_inner, event=tick, guard=can_continue_inner, actions=(inc_tick, emit_tick_always), target=s_compare)
    t_inner_next = transition(source=s_check_inner, event=tick, otherwise=True, actions=(inc_tick, inc_i, emit_tick_always), target=s_check_outer)
    t_compare_swap = transition(source=s_compare, event=tick, guard=need_swap, actions=(inc_tick, swap_and_inc_j, emit_draw), target=s_wait)
    t_compare_noswap = transition(source=s_compare, event=tick, otherwise=True, actions=(inc_tick, inc_j, emit_draw), target=s_wait)
    t_wait_running = transition(source=s_wait, event=ret_comp, guard=phase_is_running, actions=(emit_tick_if_auto,), target=s_check_inner)
    t_wait_completed = transition(source=s_wait, event=ret_comp, guard=phase_is_completed, target=s_finish)
    t_wait_idle = transition(source=s_wait, event=ret_comp, guard=phase_is_idle, target=s_start)
    t_wait_otherwise = transition(source=s_wait, event=ret_comp, otherwise=True, target=s_start)
    t_reset_check_outer = transition(source=s_check_outer, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_check_inner = transition(source=s_check_inner, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_compare = transition(source=s_compare, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_wait = transition(source=s_wait, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)
    t_reset_finish = transition(source=s_finish, event=reset, actions=(reset_state, mark_idle, emit_draw), target=s_wait)


__all__ = ["Controller", "ControllerContext"]