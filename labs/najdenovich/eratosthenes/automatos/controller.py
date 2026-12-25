"""Controller автомат решета Эратосфена."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from ciao import (
    Automaton,
    AutomatonContext,
    Emit,
    Emits,
    State,
    action,
    guard,
    provided_command,
    required_command,
    transition,
)

from ..contracts import (
    ControlsPresentation,
    SieveSnapshot,
    SnapshotPhase,
    StartInput,
    StatusPresentation,
)


@dataclass
class ControllerContext(AutomatonContext):
    n: int = 0
    x: int = 0
    y: int = 0
    B: set = field(default_factory=set)
    primes: List[int] = field(default_factory=list)
    auto_run: bool = False
    phase: SnapshotPhase = SnapshotPhase.IDLE
    ticks: int = 0
    steps: int = 0


class Controller(Automaton[ControllerContext]):
    s_start = State(initial=True)
    check_outer = State()
    check_inner = State()
    wait_inner = State()
    wait_outer = State()
    finish = State()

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
    def draw(self, snapshot: SieveSnapshot) -> None: ...

    @guard
    def B_not_empty(self, ctx: ControllerContext) -> bool:
        return len(ctx.B) > 0

    @guard
    def y_le_n(self, ctx: ControllerContext) -> bool:
        return ctx.y <= ctx.n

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
        ctx.n = input.n
        ctx.x = 0
        ctx.y = 0
        ctx.B = set(range(2, input.n + 1))
        ctx.primes = []
        ctx.auto_run = False
        ctx.phase = SnapshotPhase.RUNNING
        ctx.ticks = 0
        ctx.steps = 0

    @action
    def init_auto(self, ctx: ControllerContext, input: StartInput) -> None:
        ctx.n = input.n
        ctx.x = 0
        ctx.y = 0
        ctx.B = set(range(2, input.n + 1))
        ctx.primes = []
        ctx.auto_run = True
        ctx.phase = SnapshotPhase.RUNNING
        ctx.ticks = 0
        ctx.steps = 0

    @action
    def inc_ticks(self, ctx: ControllerContext) -> None:
        ctx.ticks += 1

    @action
    def outer_step(self, ctx: ControllerContext) -> None:
        ctx.x = min(ctx.B)
        ctx.B.remove(ctx.x)
        ctx.y = ctx.x * ctx.x
        ctx.primes.append(ctx.x)
        ctx.steps += 1

    @action
    def inner_step(self, ctx: ControllerContext) -> None:
        if ctx.y in ctx.B:
            ctx.B.remove(ctx.y)
        ctx.y += ctx.x

    @action
    def mark_completed(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.COMPLETED

    @action
    def mark_idle(self, ctx: ControllerContext) -> None:
        ctx.phase = SnapshotPhase.IDLE

    @action
    def reset_state(self, ctx: ControllerContext) -> None:
        ctx.n = 0
        ctx.x = 0
        ctx.y = 0
        ctx.B = set()
        ctx.primes = []
        ctx.auto_run = False
        ctx.ticks = 0
        ctx.steps = 0

    @action(emit=draw)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        all_nums = set(range(2, ctx.n + 1)) if ctx.n >= 2 else set()
        crossed = tuple(sorted(all_nums - ctx.B - set(ctx.primes)))
        if ctx.phase is SnapshotPhase.RUNNING and ctx.x > 0:
            cx, cy = ctx.x, ctx.y
        else:
            cx, cy = None, None
        emit(SieveSnapshot(
            n=ctx.n,
            remaining=tuple(sorted(ctx.B)),
            primes=tuple(ctx.primes),
            crossed=crossed,
            current_x=cx,
            current_y=cy,
            phase=ctx.phase,
            ticks=ctx.ticks,
            steps=ctx.steps,
        ))

    @action(emit=tick_req)
    def emit_tick_if_auto(self, ctx: ControllerContext, emit: Emit) -> None:
        if ctx.auto_run:
            emit()

    @action(emit=tick_req)
    def emit_tick(self, ctx: ControllerContext, emit: Emit) -> None:
        emit()

    t_start_step = transition(source=s_start, event=start, actions=(init_step, emit_draw), target=wait_outer)
    t_start_from_finish = transition(source=finish, event=start, actions=(init_step, emit_draw), target=wait_outer)
    t_start_auto = transition(source=s_start, event=start_auto, actions=(init_auto, emit_draw), target=wait_outer)
    t_start_auto_from_finish = transition(source=finish, event=start_auto, actions=(init_auto, emit_draw), target=wait_outer)

    t_outer = transition(source=check_outer, event=tick, guard=B_not_empty, actions=(inc_ticks, outer_step, emit_draw), target=wait_inner)
    t_outer_else = transition(source=check_outer, event=tick, otherwise=True, actions=(inc_ticks, mark_completed, emit_draw), target=wait_outer)

    t_inner = transition(source=check_inner, event=tick, guard=y_le_n, actions=(inc_ticks, inner_step, emit_draw), target=wait_inner)
    t_inner_else = transition(source=check_inner, event=tick, otherwise=True, actions=(inc_ticks, emit_draw), target=wait_outer)

    t_wait_inner_running = transition(source=wait_inner, event=ret_comp, guard=phase_running, actions=(emit_tick,), target=check_inner)
    t_wait_inner_otherwise = transition(source=wait_inner, event=ret_comp, otherwise=True, target=s_start)

    t_wait_outer_running = transition(source=wait_outer, event=ret_comp, guard=phase_running, actions=(emit_tick_if_auto,), target=check_outer)
    t_wait_outer_completed = transition(source=wait_outer, event=ret_comp, guard=phase_completed, target=finish)
    t_wait_outer_idle = transition(source=wait_outer, event=ret_comp, guard=phase_idle, target=s_start)
    t_wait_outer_otherwise = transition(source=wait_outer, event=ret_comp, otherwise=True, target=s_start)

    t_reset_check_outer = transition(source=check_outer, event=reset, actions=(reset_state, mark_idle, emit_draw), target=wait_outer)
    t_reset_check_inner = transition(source=check_inner, event=reset, actions=(reset_state, mark_idle, emit_draw), target=wait_outer)
    t_reset_wait_inner = transition(source=wait_inner, event=reset, actions=(reset_state, mark_idle, emit_draw), target=wait_outer)
    t_reset_wait_outer = transition(source=wait_outer, event=reset, actions=(reset_state, mark_idle, emit_draw), target=wait_outer)
    t_reset_finish = transition(source=finish, event=reset, actions=(reset_state, mark_idle, emit_draw), target=wait_outer)


__all__ = ["Controller", "ControllerContext"]