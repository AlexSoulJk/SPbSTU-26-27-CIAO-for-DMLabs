
"""Тесты алгоритма Bubble Sort через CIAO Runtime."""

import pytest

from ciao import Runtime

from .. import CalculationMode, StartInput, build_sample
from ..automatos import SortView
from ..contracts import SnapshotPhase


@pytest.mark.parametrize(
    "values",
    [
        (5, 4, 3, 2, 1),
        (1, 2, 3, 4, 5),
        (8, 3, 6, 1, 5, 2),
        (4, 4, 2, 2, 1),
        (-5, 3, -1, 0, 8),
        (7,),
        (0, 0, 0),
    ],
)
def test_automatic_sort(values):
    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        SortView.init_clicked,
        StartInput(
            values=values,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.values == list(sorted(values))
    assert result.phase == SnapshotPhase.COMPLETED


def test_step_by_step_sort():
    values = (5, 1, 4, 2, 8)

    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        SortView.init_clicked,
        StartInput(
            values=values,
            mode=CalculationMode.STEP_BY_STEP,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.phase != SnapshotPhase.COMPLETED

    while result.phase != SnapshotPhase.COMPLETED:
        runtime.send(sample.view, SortView.next_clicked)
        runtime.run()
        result = runtime.snapshot(sample.controller)

    assert result.values == list(sorted(values))
    assert result.comparisons == len(values) * (len(values) - 1) // 2


def test_sorted_array_has_no_swaps():
    values = (1, 2, 3, 4, 5)

    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        SortView.init_clicked,
        StartInput(
            values=values,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.values == list(values)
    assert result.swaps == 0


def test_reverse_array():
    values = (5, 4, 3, 2, 1)

    sample = build_sample()
    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        SortView.init_clicked,
        StartInput(
            values=values,
            mode=CalculationMode.RUN_TO_COMPLETION,
        ),
    )
    runtime.run()

    result = runtime.snapshot(sample.controller)

    assert result.values == [1, 2, 3, 4, 5]
    assert result.swaps == 10
