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

from ..contracts import KMapInput, Phase, Snap


def gray_code(x: int, bits: int) -> str:
    "Вычисляет зеркальный код Грея для числа x в виде строки длиной bits."
    if bits <= 0:
        return ""
    return format(x ^ (x >> 1), f"0{bits}b")

@dataclass
class KMapCtx(AutomatonContext):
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
    next_phase: Phase = Phase.IDLE


class KMapController(ControllerAutomaton[KMapCtx]):
    idle = State(initial=True)
    ready = State()
    wait = State()
    completed = State()
    done = State(final=True)

    @provided_command
    def start(self, data: KMapInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def reset(self) -> None: ...

    @provided_command
    def finish(self) -> None: ...

    @provided_command
    def ret_comp(self) -> None: ...

    @required_command
    def draw(self, snap: Snap) -> None: ...

    @guard(text="идёт заполнение")
    def is_run(self, ctx: KMapCtx) -> bool:
        return ctx.next_phase is Phase.RUN

    @guard(text="карта заполнена")
    def is_done(self, ctx: KMapCtx) -> bool:
        return ctx.next_phase is Phase.DONE

    @action(text="k := n div 2; r := 2^k; c := 2^(k + n mod 2)")
    def init_map(self, ctx: KMapCtx, data: KMapInput) -> None:
        n = max(1, min(data.n, 6))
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
        ctx.next_phase = Phase.RUN

    @action(text="M[i, j] := G(i)G(j)")
    def fill_cell(self, ctx: KMapCtx) -> None:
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

    @action(text="сброс карты")
    def clear_map(self, ctx: KMapCtx) -> None:
        ctx.i = 0
        ctx.j = 0
        ctx.cur_i = None
        ctx.cur_j = None
        ctx.g_i = ""
        ctx.g_j = ""
        ctx.val = ""
        ctx.matrix = [["" for _ in range(ctx.c)] for _ in range(ctx.r)]
        ctx.step = 0
        ctx.next_phase = Phase.IDLE

    @action(emit=draw)
    def send_snap(self, ctx: KMapCtx, emit: Emit) -> None:
        emit(
            Snap(
                n=ctx.n,
                k=ctx.k,
                r=ctx.r,
                c=ctx.c,
                cur_i=ctx.cur_i,
                cur_j=ctx.cur_j,
                g_i=ctx.g_i,
                g_j=ctx.g_j,
                val=ctx.val,
                row_codes=tuple(ctx.row_codes),
                col_codes=tuple(ctx.col_codes),
                matrix=tuple(tuple(row) for row in ctx.matrix),
                step=ctx.step,
                phase=ctx.next_phase,
            )
        )

    on_start = transition(
        source=idle,
        event=start,
        actions=(init_map, send_snap),
        target=wait,
    )
    on_tick = transition(
        source=ready,
        event=tick,
        actions=(fill_cell, send_snap),
        target=wait,
    )
    on_ret_run = transition(source=wait, event=ret_comp, guard=is_run, target=ready)
    on_ret_done = transition(source=wait, event=ret_comp, guard=is_done, target=completed)
    on_ret_idle = transition(source=wait, event=ret_comp, otherwise=True, target=idle)
    on_reset_1 = transition(source=ready, event=reset, actions=(clear_map, send_snap), target=wait)
    on_reset_2 = transition(source=completed, event=reset, actions=(clear_map, send_snap), target=wait)
    on_fin_1 = transition(source=idle, event=finish, target=done)
    on_fin_2 = transition(source=ready, event=finish, target=done)
    on_fin_3 = transition(source=completed, event=finish, target=done)


__all__ = ["KMapController", "KMapCtx"]