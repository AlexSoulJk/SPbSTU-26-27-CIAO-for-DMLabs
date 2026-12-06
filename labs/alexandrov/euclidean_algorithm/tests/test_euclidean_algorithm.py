
"""Тесты алгоритма Евклида."""

import pytest

from ciao import Runtime

from labs.alexandrov.euclidean_algorithm import (
    CalculationMode,
    StartInput,
    build_sample,
)
from labs.alexandrov.euclidean_algorithm.automatos import EuclideanView
from labs.alexandrov.euclidean_algorithm.contracts import SnapshotPhase


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (252, 105, 21),
        (48, 18, 6),
        (17, 13, 1),
        (100, 25, 25),
        (144, 60, 12),
        (7, 1, 1),
        (1, 7, 1),
        (0, 21, 21),
        (21, 0, 21),
    ],
)
def test_automatic_calculation(a, b, expected):
    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        EuclideanView.init_clicked,
        StartInput(
            a=a,
            b=b,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )

    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == expected
    assert result.b == 0
    assert result.phase is SnapshotPhase.COMPLETED
    assert result.iterations == result.tick_count


def test_step_by_step_calculation():
    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        EuclideanView.init_clicked,
        StartInput(
            a=48,
            b=18,
            mode=CalculationMode.STEP_BY_STEP,
        ),
    )

    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == 48
    assert result.b == 18
    assert result.iterations == 0
    assert result.phase is SnapshotPhase.IDLE

    runtime.send(
        sample.view,
        EuclideanView.next_clicked,
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == 18
    assert result.b == 12
    assert result.r == 12
    assert result.iterations == 1
    assert result.phase is SnapshotPhase.RUNNING

    while result.phase is not SnapshotPhase.COMPLETED:
        runtime.send(
            sample.view,
            EuclideanView.next_clicked,
        )
        runtime.run()
        result = runtime.snapshot(sample.controller)

    assert result.a == 6
    assert result.b == 0
    assert result.iterations == 3


def test_reset_after_completion():
    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        EuclideanView.init_clicked,
        StartInput(
            a=48,
            b=18,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == 6
    assert result.phase is SnapshotPhase.COMPLETED

    runtime.send(
        sample.view,
        EuclideanView.reset_clicked,
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == 48
    assert result.b == 18
    assert result.r is None
    assert result.iterations == 0
    assert result.tick_count == 0
    assert result.phase is SnapshotPhase.IDLE


def test_second_number_is_zero():
    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        EuclideanView.init_clicked,
        StartInput(
            a=35,
            b=0,
            mode=CalculationMode.STEP_BY_STEP,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.a == 35
    assert result.b == 0
    assert result.iterations == 0
    assert result.phase is SnapshotPhase.COMPLETED
