from __future__ import annotations
from dataclasses import dataclass
from ciao import (AutomatonContext, ControllerAutomaton, State, action, guard,
                  provided_command, required_command, transition, Emit)
from ..contracts import StartInput, PascalPhase


@dataclass
class BoundsContext(AutomatonContext):
    m: int = 0
    n: int = 0
    k: int = 0
    R: int | None = None
    phase: PascalPhase = PascalPhase.IDLE


class Bounds(ControllerAutomaton[BoundsContext]):
    start_state = State(initial=True)
    check_m = State()
    check_0 = State()
    check_1 = State()
    sym = State()
    wait_rows = State()
    wait_result = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...
    @provided_command
    def tick(self) -> None: ...
    @provided_command
    def ret_rows(self, R: int) -> None: ...
    @provided_command
    def ret_result(self) -> None: ...
    @provided_command
    def reset(self) -> None: ...

    @required_command
    def tick_self(self) -> None: ...
    @required_command
    def build_rows(self, m: int, k: int) -> None: ...
    @required_command
    def draw_result(self, m: int, n: int, R: int) -> None: ...

    @guard(text="n = 1 or m = n + 1")
    def is_m_or_n1(self, ctx: BoundsContext) -> bool:
        return ctx.n == 1 or ctx.m == ctx.n + 1

    @guard(text="n > m")
    def is_n_greater_m(self, ctx: BoundsContext) -> bool:
        return ctx.n > ctx.m

    @guard(text="n = m or n = 0")
    def is_n_eq_m_or_0(self, ctx: BoundsContext) -> bool:
        return ctx.n == ctx.m or ctx.n == 0

    @guard(text="n > m - n")
    def is_n_greater_m_minus_n(self, ctx: BoundsContext) -> bool:
        return ctx.n > ctx.m - ctx.n

    @action(emit=tick_self, text="Запомнить m, n")
    def init(self, ctx: BoundsContext, request: StartInput, emit: Emit) -> None:
        ctx.m, ctx.n = request.m, request.n
        ctx.phase = PascalPhase.CHECKING
        emit()

    @action(emit=draw_result, text="Ответ m")
    def return_m(self, ctx: BoundsContext, emit: Emit) -> None:
        ctx.R = ctx.m
        ctx.phase = PascalPhase.COMPLETED
        emit(ctx.m, ctx.n, ctx.R)

    @action(emit=draw_result, text="Ответ 0")
    def return_0(self, ctx: BoundsContext, emit: Emit) -> None:
        ctx.R = 0
        ctx.phase = PascalPhase.COMPLETED
        emit(ctx.m, ctx.n, ctx.R)

    @action(emit=draw_result, text="Ответ 1")
    def return_1(self, ctx: BoundsContext, emit: Emit) -> None:
        ctx.R = 1
        ctx.phase = PascalPhase.COMPLETED
        emit(ctx.m, ctx.n, ctx.R)

    @action(emit=tick_self, text="Перейти к Check0")
    def to_check0(self, ctx: BoundsContext, emit: Emit) -> None:
        emit()

    @action(emit=tick_self, text="Перейти к Check1")
    def to_check1(self, ctx: BoundsContext, emit: Emit) -> None:
        emit()

    @action(emit=tick_self, text="Перейти к Sym")
    def to_sym(self, ctx: BoundsContext, emit: Emit) -> None:
        emit()

    @action(emit=build_rows, text="k := m - n")
    def choose_k_sym(self, ctx: BoundsContext, emit: Emit) -> None:
        ctx.k = ctx.m - ctx.n
        ctx.phase = PascalPhase.RUNNING
        emit(ctx.m, ctx.k)

    @action(emit=build_rows, text="k := n")
    def choose_k_else(self, ctx: BoundsContext, emit: Emit) -> None:
        ctx.k = ctx.n
        ctx.phase = PascalPhase.RUNNING
        emit(ctx.m, ctx.k)

    @action(emit=draw_result, text="Ответ от Rows")
    def receive_rows_result(self, ctx: BoundsContext, R: int, emit: Emit) -> None:
        ctx.R = R
        ctx.phase = PascalPhase.COMPLETED
        emit(ctx.m, ctx.n, ctx.R)

    @action(text="сброс модели")
    def clear(self, ctx: BoundsContext) -> None:
        ctx.m = ctx.n = ctx.k = 0
        ctx.R = None
        ctx.phase = PascalPhase.IDLE

    on_start = transition(source=start_state, event=start, actions=(init,), target=check_m)
    on_check_m_yes = transition(source=check_m, event=tick, guard=is_m_or_n1, actions=(return_m,), target=wait_result)
    on_check_m_no = transition(source=check_m, event=tick, otherwise=True, actions=(to_check0,), target=check_0)
    on_check_0_yes = transition(source=check_0, event=tick, guard=is_n_greater_m, actions=(return_0,), target=wait_result)
    on_check_0_no = transition(source=check_0, event=tick, otherwise=True, actions=(to_check1,), target=check_1)
    on_check_1_yes = transition(source=check_1, event=tick, guard=is_n_eq_m_or_0, actions=(return_1,), target=wait_result)
    on_check_1_no = transition(source=check_1, event=tick, otherwise=True, actions=(to_sym,), target=sym)
    on_sym_yes = transition(source=sym, event=tick, guard=is_n_greater_m_minus_n, actions=(choose_k_sym,), target=wait_rows)
    on_sym_no = transition(source=sym, event=tick, otherwise=True, actions=(choose_k_else,), target=wait_rows)
    on_rows_done = transition(source=wait_rows, event=ret_rows, actions=(receive_rows_result,), target=wait_result)
    on_result_ack = transition(source=wait_result, event=ret_result, target=finish)

    on_reset_check_m = transition(source=check_m, event=reset, actions=(clear,), target=start_state)
    on_reset_check_0 = transition(source=check_0, event=reset, actions=(clear,), target=start_state)
    on_reset_check_1 = transition(source=check_1, event=reset, actions=(clear,), target=start_state)
    on_reset_sym = transition(source=sym, event=reset, actions=(clear,), target=start_state)
    on_reset_wait_rows = transition(source=wait_rows, event=reset, actions=(clear,), target=start_state)
    on_reset_wait_result = transition(source=wait_result, event=reset, actions=(clear,), target=start_state)
    on_reset_finish = transition(source=finish, event=reset, actions=(clear,), target=start_state)