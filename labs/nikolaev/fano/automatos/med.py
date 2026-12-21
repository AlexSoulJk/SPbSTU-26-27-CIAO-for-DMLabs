
from __future__ import annotations

from dataclasses import dataclass

from ciao import (
    AutomatonContext,
    ControllerAutomaton,
    Emit,
    State,
    action,
    provided_command,
    required_command,
    transition,
)

from ..contracts import SplitRequest, SplitResult


@dataclass
class MedContext(AutomatonContext):
    last_result: SplitResult | None = None


class FanoMed(ControllerAutomaton[MedContext]):
    idle = State(initial=True)
    ready = State()

    @provided_command
    def calculate(self, request: SplitRequest) -> None: ...

    @required_command
    def result(self, result: SplitResult) -> None: ...

    @action(emit=result)
    def find_split(self, ctx: MedContext, request: SplitRequest, emit: Emit) -> None:
        probabilities = request.probabilities
        if len(probabilities) < 2:
            raise ValueError(...)

        total = sum(probabilities)
        left_sum = 0.0
        best_position = 1
        best_difference = float("inf")
        best_left_sum = 0.0
        best_right_sum = total
        ticks = 0

        for position in range(1, len(probabilities)):
            ticks += 1
            left_sum += probabilities[position - 1]
            right_sum = total - left_sum
            difference = abs(left_sum - right_sum)

            if difference < best_difference:
                best_difference = difference
                best_position = position
                best_left_sum = left_sum
                best_right_sum = right_sum

        result = SplitResult(
            position=best_position,
            left_sum=best_left_sum,
            right_sum=best_right_sum,
            ticks=ticks,
        )
        ctx.last_result = result
        emit(result)

    on_calculate = transition(
        source=idle,
        event=calculate,
        actions=(find_split,),
        target=ready,
    )

    on_calculate_again = transition(
        source=ready,
        event=calculate,
        actions=(find_split,),
        target=ready,
    )


__all__ = ["FanoMed", "MedContext"]
