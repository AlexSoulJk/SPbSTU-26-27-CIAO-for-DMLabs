"""Controller автомата Карты Карно (код Грея)."""
from __future__ import annotations
from dataclasses import dataclass, field
from ciao import (
    AutomatonContext, ControllerAutomaton, Emit, State,
    action, guard, provided_command, required_command, transition,
)
from ..contracts import KarnaughInput, KarnaughSnapshot, Phase, gray_code


@dataclass
class KarnaughContext(AutomatonContext):
    n: int = 3
    k: int = 1
    r: int = 2
    c: int = 4
    i: int = 0
    j: int = 0
    cur_i: int | None = None
    cur_j: int | None = None
    g_i: str = ""
    g_j: str = ""
    val: str = ""
    row_codes: list[str] = field(default_factory=list)
    col_codes: list[str] = field(default_factory=list)
    matrix: list[list[str]] = field(default_factory=list)
    step: int = 0
    ticks: int = 0
    mode: str = "step"
    next_phase: Phase = Phase.IDLE


class KarnaughController(ControllerAutomaton[KarnaughContext]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, data: KarnaughInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, snap: KarnaughSnapshot) -> None: ...

    @required_command
    def continue_run(self) -> None: ...

    @guard
    def is_valid_step(self, ctx: KarnaughContext, data: KarnaughInput) -> bool:
        return 1 <= data.n <= 6 and data.mode == "step"

    @guard
    def is_valid_auto(self, ctx: KarnaughContext, data: KarnaughInput) -> bool:
        return 1 <= data.n <= 6 and data.mode == "auto"

    @guard
    def is_run_step(self, ctx: KarnaughContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "step"

    @guard
    def is_run_auto(self, ctx: KarnaughContext) -> bool:
        return ctx.next_phase is Phase.RUN and ctx.mode == "auto"

    @guard
    def is_done(self, ctx: KarnaughContext) -> bool:
        return ctx.next_phase is Phase.DONE

    @action
    def init_map(self, ctx: KarnaughContext, data: KarnaughInput) -> None:
        n = data.n
        ctx.n = n
        ctx.k = n // 2
        col_bits = n - ctx.k
        ctx.r = 1 << ctx.k
        ctx.c = 1 << col_bits
        ctx.i = 0
        ctx.j = 0
        ctx.cur_i = None
        ctx.cur_j = None
        ctx.g_i = ""
        ctx.g_j = ""
        ctx.val = ""
        ctx.row_codes = [gray_code(idx, ctx.k) for idx in range(ctx.r)]
        ctx.col_codes = [gray_code(idx, col_bits) for idx in range(ctx.c)]
        ctx.matrix = [["" for _ in range(ctx.c)] for _ in range(ctx.r)]
        ctx.step = 0
        ctx.ticks = 0
        ctx.mode = data.mode
        ctx.next_phase = Phase.RUN

    @action
    def reject_invalid(self, ctx: KarnaughContext, data: KarnaughInput) -> None:
        ctx.next_phase = Phase.IDLE
        ctx.ticks = 0

    @action
    def fill_cell(self, ctx: KarnaughContext) -> None:
        ctx.ticks += 1
        ctx.cur_i = ctx.i
        ctx.cur_j = ctx.j
        ctx.g_i = ctx.row_codes[ctx.i]
        ctx.g_j = ctx.col_codes[ctx.j]
        ctx.val = ctx.g_i + ctx.g_j
        ctx.matrix[ctx.i][ctx.j] = ctx.val
        ctx.step += 1
        if ctx.j + 1 < ctx.c:
            ctx.j += 1
        else:
            ctx.j = 0
            ctx.i += 1
        ctx.next_phase = Phase.DONE if ctx.i >= ctx.r else Phase.RUN

    @action
    def clear_map(self, ctx: KarnaughContext) -> None:
        ctx.i = 0
        ctx.j = 0
        ctx.cur_i = None
        ctx.cur_j = None
        ctx.g_i = ""
        ctx.g_j = ""
        ctx.val = ""
        ctx.matrix = [["" for _ in range(ctx.c)] for _ in range(ctx.r)]
        ctx.step = 0
        ctx.ticks = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: KarnaughContext, emit: Emit) -> None:
        emit(
            KarnaughSnapshot(
                n=ctx.n, k=ctx.k, r=ctx.r, c=ctx.c,
                cur_i=ctx.cur_i, cur_j=ctx.cur_j,
                g_i=ctx.g_i, g_j=ctx.g_j, val=ctx.val,
                row_codes=tuple(ctx.row_codes),
                col_codes=tuple(ctx.col_codes),
                matrix=tuple(tuple(row) for row in ctx.matrix),
                step=ctx.step, ticks=ctx.ticks,
                phase=ctx.next_phase,
            )
        )

    @action(emit=continue_run)
    def schedule_next(self, ctx: KarnaughContext, emit: Emit) -> None:
        emit()

    on_start_step = transition(
        source=idle, event=start, guard=is_valid_step,
        actions=(init_map, send_snap), target=wait,
    )
    on_start_auto = transition(
        source=idle, event=start, guard=is_valid_auto,
        actions=(init_map, send_snap), target=wait,
    )
    on_start_invalid = transition(
        source=idle, event=start, otherwise=True,
        actions=(reject_invalid, send_snap), target=wait,
    )
    on_tick = transition(
        source=ready, event=tick,
        actions=(fill_cell, send_snap), target=wait,
    )
    on_ret_run_step = transition(
        source=wait, event=ret_comp, guard=is_run_step,
        actions=(), target=ready,
    )
    on_ret_run_auto = transition(
        source=wait, event=ret_comp, guard=is_run_auto,
        actions=(schedule_next,), target=ready,
    )
    on_ret_done = transition(
        source=wait, event=ret_comp, guard=is_done,
        target=completed,
    )
    on_ret_idle = transition(
        source=wait, event=ret_comp, otherwise=True,
        target=idle,
    )
    on_reset_1 = transition(
        source=ready, event=reset,
        actions=(clear_map, send_snap), target=wait,
    )
    on_reset_2 = transition(
        source=completed, event=reset,
        actions=(clear_map, send_snap), target=wait,
    )
    on_fin_1 = transition(source=idle, event=finish, target=done)
    on_fin_2 = transition(source=ready, event=finish, target=done)
    on_fin_3 = transition(source=completed, event=finish, target=done)