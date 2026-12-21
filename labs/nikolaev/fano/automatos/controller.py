from __future__ import annotations

import math

from dataclasses import dataclass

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

from ..contracts import StartInput, SplitRequest, SplitResult, FanoSnapshot


@dataclass
class ControllerContext(AutomatonContext):
    items: list | None = None
    pending_groups: list | None = None
    current_group: tuple[int, ...] = ()
    phase: str = "idle"
    message: str = "Ожидание запуска"
    finished: bool = False
    split_left: tuple[str, ...] = ()
    split_right: tuple[str, ...] = ()
    ticks: int = 0


class Controller(ControllerAutomaton[ControllerContext]):
    idle = State(initial=True)
    ready = State()
    waiting_split = State()
    finish = State(final=True)

    @provided_command
    def start(self, request: StartInput) -> None: ...

    @provided_command
    def tick(self) -> None: ...

    @provided_command
    def split_result(self, result: SplitResult) -> None: ...

    @required_command
    def calculate_split(self, request: SplitRequest) -> None: ...

    @required_command
    def draw(self, snapshot: FanoSnapshot) -> None: ...

    @guard(text="есть группы для разделения")
    def has_groups(self, ctx: ControllerContext) -> bool:
        return bool(ctx.pending_groups)

    @guard(text="групп для разделения больше нет")
    def no_groups(self, ctx: ControllerContext) -> bool:
        return not ctx.pending_groups

    @action(text="инициализировать алгоритм Фано")
    def initialize(self, ctx: ControllerContext, request: StartInput) -> None:
        data = list(request.symbols)

        if not data:
            raise ValueError("Добавьте хотя бы один символ")

        symbols = [symbol for symbol, _ in data]

        if len(set(symbols)) != len(symbols):
            raise ValueError("Символы не должны повторяться")

        for symbol, probability in data:
            if not symbol.strip():
                raise ValueError("Символ не может быть пустым")

            if not math.isfinite(probability):
                raise ValueError(
                    f"Вероятность символа {symbol} должна быть конечным числом"
                )

            if probability <= 0:
                raise ValueError(
                    f"Вероятность символа {symbol} должна быть больше нуля"
                )

        total = sum(probability for _, probability in data)

        if not math.isfinite(total):
            raise ValueError("Сумма вероятностей должна быть конечным числом")

        if total <= 0:
            raise ValueError("Сумма вероятностей должна быть больше нуля")

        ctx.items = [
            {
                "symbol": symbol,
                "probability": probability / total,
                "code": "",
            }
            for symbol, probability in data
        ]

        ctx.items.sort(
            key=lambda item: item["probability"],
            reverse=True,
        )

        ctx.pending_groups = []
        ctx.current_group = ()
        ctx.finished = False
        ctx.phase = "start"
        ctx.message = "Символы отсортированы по убыванию вероятности"
        ctx.split_left = ()
        ctx.split_right = ()
        ctx.ticks = 0

        if len(ctx.items) == 1:
            ctx.items[0]["code"] = "0"
            ctx.finished = True
            ctx.phase = "finished"
            ctx.message = "Для единственного символа назначен код 0"
        else:
            ctx.pending_groups.append(tuple(range(len(ctx.items))))

    @action(emit=calculate_split)
    def request_split(self, ctx: ControllerContext, emit: Emit) -> None:
        if not ctx.pending_groups:
            return

        ctx.current_group = ctx.pending_groups.pop()

        probabilities = tuple(
            ctx.items[index]["probability"]
            for index in ctx.current_group
        )

        emit(SplitRequest(probabilities=probabilities))

    @action(emit=draw)
    def apply_split(
        self,
        ctx: ControllerContext,
        result: SplitResult,
        emit: Emit,
    ) -> None:
        indices = ctx.current_group
        position = result.position

        left_indices = indices[:position]
        right_indices = indices[position:]

        if not left_indices or not right_indices:
            raise ValueError("Некорректное разделение группы")

        left_symbols = tuple(
            ctx.items[index]["symbol"]
            for index in left_indices
        )
        right_symbols = tuple(
            ctx.items[index]["symbol"]
            for index in right_indices
        )

        for index in left_indices:
            ctx.items[index]["code"] += "0"

        for index in right_indices:
            ctx.items[index]["code"] += "1"

        ctx.split_left = left_symbols
        ctx.split_right = right_symbols
        ctx.ticks += 1 + result.ticks
        ctx.phase = "split"
        ctx.message = (
            f"Левая группа: {', '.join(left_symbols)}; "
            f"правая группа: {', '.join(right_symbols)}"
        )

        # Правую группу кладём первой, чтобы левой заняться следующей.
        if len(right_indices) > 1:
            ctx.pending_groups.append(tuple(right_indices))

        if len(left_indices) > 1:
            ctx.pending_groups.append(tuple(left_indices))

        if not ctx.pending_groups:
            ctx.finished = True
            ctx.phase = "finished"
            ctx.message = "Кодирование Фано завершено"

    @action(emit=draw)
    def publish_step(self, ctx: ControllerContext, emit: Emit) -> None:
        items = ctx.items or []

        emit(
            FanoSnapshot(
                symbols=tuple(
                    (
                        item["symbol"],
                        item["probability"],
                        item["code"] or "—",
                    )
                    for item in items
                ),
                phase=ctx.phase,
                message=ctx.message,
                finished=ctx.finished,
                split_left=ctx.split_left,
                split_right=ctx.split_right,
                ticks=ctx.ticks,
            )
        )

    on_start = transition(
        source=idle,
        event=start,
        actions=(initialize, publish_step),
        target=ready,
    )

    on_restart = transition(
        source=finish,
        event=start,
        actions=(initialize, publish_step),
        target=ready,
    )

    on_tick = transition(
        source=ready,
        event=tick,
        guard=has_groups,
        actions=(request_split,),
        target=waiting_split,
    )

    on_tick_finished = transition(
        source=ready,
        event=tick,
        otherwise=True,
        actions=(publish_step,),
        target=finish,
    )

    on_split_result = transition(
        source=waiting_split,
        event=split_result,
        actions=(apply_split, publish_step),
        target=ready,
    )
    on_restart_ready = transition(
        source=ready,
        event=start,
        actions=(initialize, publish_step),
        target=ready,
    )


__all__ = ["Controller", "ControllerContext"]
