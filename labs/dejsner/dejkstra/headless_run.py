from dataclasses import dataclass

from ciao import Runtime

from .contracts import (
    INF,
    CalculationMode,
    StartInput,
    validate_matrix,
    example_graph,
    format_weight,
)

from .program import build_sample

from .automatos.view import DijkstraView


@dataclass(frozen=True)
class CalculationResult:
    T: tuple
    Pi: tuple
    inQ: tuple

    frames: tuple

    tick_count: int
    view_tick_count: int

    @property
    def total_ticks(self):
        return self.tick_count + self.view_tick_count


def run_calculation(
    matrix,
    s=1,
    mode=CalculationMode.RUN_TO_COMPLETION,
):
    matrix = validate_matrix(matrix, s)

    sample = build_sample()

    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        DijkstraView.init_clicked,
        StartInput(matrix, s, mode),
    )

    runtime.run()

    while (
        runtime.snapshot(sample.view).state
        is DijkstraView.paused
    ):
        runtime.send(
            sample.view,
            DijkstraView.next_clicked,
        )

        runtime.run()

    controller = runtime.snapshot(
        sample.controller
    ).context

    view = runtime.snapshot(
        sample.view
    ).context

    controller_ticks = sum(
        1
        for event in runtime.trace
        if event.object_name == "controller"
        and event.operation == "tick"
    )

    view_ticks = sum(
        1
        for event in runtime.trace
        if event.object_name == "view"
        and event.operation == "tick"
    )

    assert controller_ticks == controller.tick_count
    assert view_ticks == view.view_ticks

    return CalculationResult(
        T=tuple(controller.T[1:]),
        Pi=tuple(controller.Pi[1:]),
        inQ=tuple(controller.inQ[1:]),
        frames=tuple(view.frames),
        tick_count=controller_ticks,
        view_tick_count=view_ticks,
    )


def expected_ticks(p, r):
    e = r + int(r < p)

    return p + 2 + 2 * (p + 1) * (r + e)


def restore_path(Pi, s, target):
    if target == s:
        return (s,)

    if Pi[target - 1] == 0:
        return ()

    path = []
    current = target

    while current != 0:
        path.append(current)

        if current == s:
            return tuple(reversed(path))

        current = Pi[current - 1]

        if len(path) > len(Pi):
            raise ValueError("Цикл предшественников.")

    return ()


def check_paths(matrix, s, result):
    for target, distance in enumerate(
        result.T,
        start=1,
    ):
        path = restore_path(
            result.Pi,
            s,
            target,
        )

        if distance == INF:
            assert path == ()
            continue

        assert path[0] == s
        assert path[-1] == target

        weight = sum(
            matrix[u - 1][v - 1]
            for u, v in zip(path, path[1:])
        )

        assert weight == distance


def check_case(
    name,
    matrix,
    s,
    expected_T,
    expected_Pi,
    expected_u,
):
    auto = run_calculation(
        matrix,
        s,
        CalculationMode.RUN_TO_COMPLETION,
    )

    step = run_calculation(
        matrix,
        s,
        CalculationMode.STEP_BY_STEP,
    )

    assert auto == step

    assert auto.T == expected_T
    assert auto.Pi == expected_Pi

    assert tuple(
        frame.u for frame in auto.frames
    ) == expected_u

    p = len(matrix)

    r = sum(
        value != INF
        for value in auto.T
    )

    assert auto.tick_count == expected_ticks(p, r)

    assert auto.view_tick_count == r + 1
    assert len(auto.frames) == r + 1

    check_paths(matrix, s, auto)

    print(name)

    print(
        "T:",
        tuple(format_weight(x) for x in auto.T),
    )

    print("Pi:", auto.Pi)
    print("Frames:", len(auto.frames))
    print("Controller tick:", auto.tick_count)
    print("View tick:", auto.view_tick_count)
    print("Total tick:", auto.total_ticks)

    print("PASSED")
    print()


def main():
    check_case(
        "Example G1",
        example_graph(),
        1,
        (0, 3, 2, 8, 10),
        (0, 3, 1, 2, 4),
        (0, 1, 3, 2, 4, 5),
    )

    check_case(
        "Unreachable vertices",
        (
            (INF, 2, INF),
            (INF, INF, INF),
            (INF, INF, INF),
        ),
        1,
        (0, 2, INF),
        (0, 1, 0),
        (0, 1, 2),
    )

    check_case(
        "Single vertex",
        ((INF,),),
        1,
        (0,),
        (0,),
        (0, 1),
    )

    check_case(
        "Zero weight",
        (
            (INF, 0, 5),
            (INF, INF, 2),
            (INF, INF, INF),
        ),
        1,
        (0, 0, 2),
        (0, 1, 2),
        (0, 1, 2, 3),
    )

    check_case(
        "Equal distances",
        (
            (INF, 2, 2),
            (INF, INF, INF),
            (INF, INF, INF),
        ),
        1,
        (0, 2, 2),
        (0, 1, 1),
        (0, 1, 2, 3),
    )

    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()