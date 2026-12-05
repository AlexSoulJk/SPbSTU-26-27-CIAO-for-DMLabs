
# -*- coding: cp1251 -*-

from __future__ import annotations

from ciao import Runtime

from .contracts import (
    CalculationMode,
    StartInput,
)

from .automatos.controller import Controller
from .automatos.view import View
from .program import build_sample


def example_graph():

    return (
        (0, 1, 0, 1),
        (1, 0, 1, 1),
        (0, 1, 0, 1),
        (1, 1, 1, 0),
    )


def validate_matrix(matrix):

    p = len(matrix)

    if p == 0:
        raise ValueError("Граф должен содержать вершины.")

    if any(len(row) != p for row in matrix):
        raise ValueError("Матрица должна быть квадратной.")

    for i in range(p):

        if matrix[i][i] != 0:
            raise ValueError("Петли не допускаются.")

        for j in range(p):

            if matrix[i][j] not in (0, 1):
                raise ValueError(
                    "Матрица должна содержать 0 и 1."
                )

            if matrix[i][j] != matrix[j][i]:
                raise ValueError(
                    "Матрица должна быть симметричной."
                )


def run_calculation(
    matrix,
    mode=CalculationMode.RUN_TO_COMPLETION,
):

    matrix = tuple(
        tuple(row) for row in matrix
    )

    validate_matrix(matrix)

    sample = build_sample()

    runtime = Runtime(sample.program)

    request = StartInput(
        p=len(matrix),
        A=matrix,
        mode=mode,
    )

    runtime.send(
        sample.view,
        View.init_clicked,
        request,
    )

    runtime.run()

    while (
        runtime.snapshot(sample.controller).state
        is Controller.ready
    ):

        runtime.send(
            sample.view,
            View.next_clicked,
        )

        runtime.run()

    controller = runtime.snapshot(
        sample.controller
    ).context

    view = runtime.snapshot(
        sample.view
    ).context

    result = tuple(
        i
        for i in range(1, controller.p + 1)
        if controller.X[i] == 1
    )

    algorithm_ticks = sum(
        1
        for event in runtime.trace
        if event.operation == "tick"
        and event.object_name in (
            "controller",
            "selector",
            "remover",
        )
    )

    view_ticks = sum(
        1
        for event in runtime.trace
        if event.operation == "tick"
        and event.object_name == "view"
    )

    return (
        result,
        tuple(view.frames),
        algorithm_ticks,
        view_ticks,
    )


def check_result(matrix, result):

    selected = set(result)

    # Independence

    for u in selected:
        for v in selected:

            if matrix[u - 1][v - 1] == 1:
                return False

    # Maximality

    for v in range(1, len(matrix) + 1):

        if v not in selected:

            if not any(
                matrix[v - 1][u - 1] == 1
                for u in selected
            ):
                return False

    return True


def main():

    tests = (
        (
            "G1",
            example_graph(),
            (1, 3),
        ),
        (
            "Empty graph",
            (
                (0, 0, 0),
                (0, 0, 0),
                (0, 0, 0),
            ),
            (1, 2, 3),
        ),
        (
            "Complete graph",
            (
                (0, 1, 1),
                (1, 0, 1),
                (1, 1, 0),
            ),
            (1,),
        ),
        (
            "One vertex",
            ((0,),),
            (1,),
        ),
    )

    for name, matrix, expected in tests:

        result, frames, ticks, view_ticks = (
            run_calculation(matrix)
        )

        p = len(matrix)
        k = len(result)

        expected_ticks = (
            3 * p * p
            + 3 * p
            + 2
            + k * (4 * p + 3)
        )

        expected_view_ticks = 4 * k + 4

        print("=" * 40)
        print("Test:", name)
        print("X =", result)
        print("|X| =", len(result))
        print("Frames:", len(frames))
        print("Tick:", ticks)
        print("Tick with View:", ticks + view_ticks)

        assert result == expected

        assert check_result(matrix, result)

        assert ticks == expected_ticks

        assert view_ticks == expected_view_ticks

        assert len(frames) == 2 * k + 2

        assert frames[-1].tick_count == ticks

        assert (
            frames[-1].view_tick_count
            == ticks + view_ticks
        )

        step_result = run_calculation(
            matrix,
            CalculationMode.STEP_BY_STEP,
        )

        assert step_result == (
            result,
            frames,
            ticks,
            view_ticks,
        )

        print("PASSED")

    print("=" * 40)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
