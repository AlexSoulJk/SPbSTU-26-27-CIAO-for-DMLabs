from __future__ import annotations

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

from ..contracts import ApplyCommand, StartPayload, StatusCommand, StepPayload

@dataclass
class ControllerContext(AutomatonContext):
    a: list[int] = field(default_factory=list)
    b: list[int] = field(default_factory=list)
    i: int = 0
    j: int = 0
    last_action: str = ""
    last_value: int | None = None
    result: list[int] = field(default_factory=list)
    compute_steps: int = 0

class SetDifferenceController(ControllerAutomaton[ControllerContext]):

    idle = State(initial=True)
    running = State()
    wait_view = State()
    finish = State()

    @provided_command
    def start(self, payload: StartPayload) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command(text="передаёт состояние шага слияния во View")
    def draw_step(self, payload: StepPayload) -> None: ...

    @required_command(external=True, text="выдаёт очередной элемент разности S(x)")
    def apply(self, cmd: ApplyCommand) -> None: ...

    @required_command(text="сигнализирует о завершении алгоритма")
    def done(self, cmd: StatusCommand) -> None: ...

    @guard(text="i < len(A) and j >= len(B)")
    def has_tail_a(self, ctx: ControllerContext) -> bool:
        return ctx.i < len(ctx.a) and ctx.j >= len(ctx.b)

    @guard(text="i < len(A) and j < len(B) and A[i] < B[j]")
    def a_less_b(self, ctx: ControllerContext) -> bool:
        return ctx.i < len(ctx.a) and ctx.j < len(ctx.b) and ctx.a[ctx.i] < ctx.b[ctx.j]

    @guard(text="i < len(A) and j < len(B) and A[i] == B[j]")
    def a_eq_b(self, ctx: ControllerContext) -> bool:
        return ctx.i < len(ctx.a) and ctx.j < len(ctx.b) and ctx.a[ctx.i] == ctx.b[ctx.j]

    @guard(text="i < len(A) and j < len(B) and A[i] > B[j]")
    def a_gt_b(self, ctx: ControllerContext) -> bool:
        return ctx.i < len(ctx.a) and ctx.j < len(ctx.b) and ctx.a[ctx.i] > ctx.b[ctx.j]

    @action
    def initialize(self, ctx: ControllerContext, payload: StartPayload) -> None:
        ctx.a = list(payload.a)
        ctx.b = list(payload.b)
        ctx.i = 0
        ctx.j = 0
        ctx.last_action = ""
        ctx.last_value = None
        ctx.result = []
        ctx.compute_steps = 0

    @action(emit=apply)
    def step_emit_a(self, ctx: ControllerContext, emit: Emit) -> None:
        val = ctx.a[ctx.i]
        ctx.last_action = "emit"
        ctx.last_value = val
        ctx.result.append(val)
        ctx.i += 1
        ctx.compute_steps += 1
        emit(ApplyCommand(value=val))

    @action
    def step_skip_equal(self, ctx: ControllerContext) -> None:
        ctx.last_action = "skip_equal"
        ctx.last_value = ctx.a[ctx.i]
        ctx.i += 1
        ctx.j += 1
        ctx.compute_steps += 1

    @action
    def step_advance_b(self, ctx: ControllerContext) -> None:
        ctx.last_action = "advance_b"
        ctx.last_value = ctx.b[ctx.j]
        ctx.j += 1
        ctx.compute_steps += 1

    @action(emit=apply)
    def step_tail_a(self, ctx: ControllerContext, emit: Emit) -> None:
        val = ctx.a[ctx.i]
        ctx.last_action = "tail_emit"
        ctx.last_value = val
        ctx.result.append(val)
        ctx.i += 1
        ctx.compute_steps += 1
        emit(ApplyCommand(value=val))

    @action(emit=draw_step)
    def emit_draw(self, ctx: ControllerContext, emit: Emit) -> None:
        emit(
            StepPayload(
                a=tuple(ctx.a),
                b=tuple(ctx.b),
                i=ctx.i,
                j=ctx.j,
                action=ctx.last_action,
                value=ctx.last_value,
                compute_steps=ctx.compute_steps,
            )
        )

    @action(emit=done)
    def emit_done(self, ctx: ControllerContext, emit: Emit) -> None:
        diff_str = ", ".join(map(str, ctx.result)) if ctx.result else "∅"
        emit(
            StatusCommand(
                text=f"Готово! A \\ B = [{diff_str}]",
                finished=True,
                compute_steps=ctx.compute_steps,
            )
        )

    on_start_idle = transition(source=idle, event=start, actions=(initialize,), target=running)
    on_start_running = transition(source=running, event=start, actions=(initialize,), target=running)
    on_start_wait = transition(source=wait_view, event=start, actions=(initialize,), target=running)
    on_start_finish = transition(source=finish, event=start, actions=(initialize,), target=running)

    on_emit_a = transition(
        source=running,
        event=tick,
        guard=a_less_b,
        actions=(step_emit_a, emit_draw),
        target=wait_view,
    )
    on_skip_equal = transition(
        source=running,
        event=tick,
        guard=a_eq_b,
        actions=(step_skip_equal, emit_draw),
        target=wait_view,
    )
    on_advance_b = transition(
        source=running,
        event=tick,
        guard=a_gt_b,
        actions=(step_advance_b, emit_draw),
        target=wait_view,
    )
    on_tail_a = transition(
        source=running,
        event=tick,
        guard=has_tail_a,
        actions=(step_tail_a, emit_draw),
        target=wait_view,
    )
    on_done = transition(
        source=running,
        event=tick,
        otherwise=True,
        actions=(emit_done,),
        target=finish,
    )
    on_ret_comp = transition(
        source=wait_view,
        event=ret_comp,
        target=running,
    )

__all__ = ["ControllerContext", "SetDifferenceController"]