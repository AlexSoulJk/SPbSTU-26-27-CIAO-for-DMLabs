from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (AutomatonContext, ControllerAutomaton, State, action, guard,
                  provided_command, required_command, transition, Emit)
from ..contracts import PascalPhase


@dataclass
class RowsContext(AutomatonContext):
    m: int = 0
    k: int = 0
    i: int = 0
    j: int = 0
    u: int = 0
    v: int = 0
    A: list[int] = field(default_factory=list)
    phase: PascalPhase = PascalPhase.IDLE


class Rows(ControllerAutomaton[RowsContext]):
    idle = State(initial=True)
    init = State()
    wait_base = State()
    row = State()
    col = State()
    wait_step = State()

    @provided_command
    def build_rows(self, m: int, k: int) -> None: ...
    @provided_command
    def tick(self) -> None: ...
    @provided_command
    def ret_row(self) -> None: ...
    @provided_command
    def reset(self) -> None: ...

    @required_command
    def tick_self(self) -> None: ...
    @required_command
    def draw_base(self, A: tuple[int, ...]) -> None: ...
    @required_command
    def draw_step(self, i: int, j: int, A: tuple[int, ...], u: int, v: int) -> None: ...
    @required_command
    def ret_rows(self, R: int) -> None: ...

    @guard(text="i <= k")
    def has_i(self, ctx: RowsContext) -> bool:
        return ctx.i <= ctx.k

    @guard(text="i <= m - k")
    def has_row(self, ctx: RowsContext) -> bool:
        return ctx.i <= ctx.m - ctx.k

    @guard(text="j <= k")
    def has_col(self, ctx: RowsContext) -> bool:
        return ctx.j <= ctx.k

    @action(emit=tick_self, text="A := array(0, k), i := 0")
    def init_array(self, ctx: RowsContext, m: int, k: int, emit: Emit) -> None:
        ctx.m, ctx.k = m, k
        ctx.A = [0] * (k + 1)
        ctx.i = 0
        ctx.phase = PascalPhase.INITIALIZING
        emit()

    @action(emit=tick_self, text="A[i] := 1, i := i + 1")
    def fill_one(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.A[ctx.i] = 1
        ctx.i += 1
        emit()

    @action(emit=draw_base, text="Показать нулевую строку")
    def send_base(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.phase = PascalPhase.RUNNING
        emit(tuple(ctx.A))

    @action(emit=tick_self, text="i := 1")
    def start_rows(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.i = 1
        emit()

    @action(emit=tick_self, text="j := 1")
    def start_cols(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.j = 1
        emit()

    @action(emit=draw_step, text="U: u := A[j], v := A[j-1], A[j] := u + v")
    def compute_cell(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.u = ctx.A[ctx.j]
        ctx.v = ctx.A[ctx.j - 1]
        ctx.A[ctx.j] = ctx.u + ctx.v
        emit(ctx.i, ctx.j, tuple(ctx.A), ctx.u, ctx.v)

    @action(emit=tick_self, text="i := i + 1")
    def next_row(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.i += 1
        emit()

    @action(emit=tick_self, text="j := j + 1")
    def next_col(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.j += 1
        emit()

    @action(emit=ret_rows, text="Вернуть A[k]")
    def return_result(self, ctx: RowsContext, emit: Emit) -> None:
        ctx.phase = PascalPhase.COMPLETED
        emit(ctx.A[ctx.k])

    @action(text="сброс модели")
    def clear(self, ctx: RowsContext) -> None:
        ctx.m = ctx.k = ctx.i = ctx.j = ctx.u = ctx.v = 0
        ctx.A = []
        ctx.phase = PascalPhase.IDLE

    on_build = transition(source=idle, event=build_rows, actions=(init_array,), target=init)
    on_init_step = transition(source=init, event=tick, guard=has_i, actions=(fill_one,), target=init)
    on_init_done = transition(source=init, event=tick, otherwise=True, actions=(send_base,), target=wait_base)
    on_base_ack = transition(source=wait_base, event=ret_row, actions=(start_rows,), target=row)
    on_row_enter = transition(source=row, event=tick, guard=has_row, actions=(start_cols,), target=col)
    on_row_done = transition(source=row, event=tick, otherwise=True, actions=(return_result,), target=idle)
    on_col_step = transition(source=col, event=tick, guard=has_col, actions=(compute_cell,), target=wait_step)
    on_col_done = transition(source=col, event=tick, otherwise=True, actions=(next_row,), target=row)
    on_step_ack = transition(source=wait_step, event=ret_row, actions=(next_col,), target=col)

    on_reset_init = transition(source=init, event=reset, actions=(clear,), target=idle)
    on_reset_wait_base = transition(source=wait_base, event=reset, actions=(clear,), target=idle)
    on_reset_row = transition(source=row, event=reset, actions=(clear,), target=idle)
    on_reset_col = transition(source=col, event=reset, actions=(clear,), target=idle)
    on_reset_wait_step = transition(source=wait_step, event=reset, actions=(clear,), target=idle)