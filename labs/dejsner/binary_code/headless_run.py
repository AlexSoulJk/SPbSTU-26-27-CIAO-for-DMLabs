from dataclasses import dataclass

from ciao import Runtime

from .contracts import (
    CalculationMode,
    StartInput,
    Completion,
    validate_number,
)

from .program import build_sample

from .automatos.view import BinaryView


@dataclass(frozen=True)
class CalculationResult:
    result: Completion
    frames: tuple

    @property
    def binary(self):
        return self.result.binary

    @property
    def tick_count(self):
        return self.result.tick_count

    @property
    def view_tick_count(self):
        return self.result.view_tick_count

    @property
    def total_ticks(self):
        return self.result.total_ticks


def run_calculation(
    number,
    mode=CalculationMode.RUN_TO_COMPLETION,
):
    number = validate_number(number)

    sample = build_sample()

    runtime = Runtime(sample.program)

    runtime.send(
        sample.view,
        BinaryView.init_clicked,
        StartInput(number, mode),
    )

    runtime.run()

    while (
        runtime.snapshot(sample.view).state
        is BinaryView.paused
    ):
        runtime.send(
            sample.view,
            BinaryView.next_clicked,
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

    assert view.finished

    assert controller.N == 0

    assert controller_ticks == controller.tick_count
    assert view_ticks == view.view_ticks

    assert view.result.tick_count == controller_ticks
    assert view.result.view_tick_count == view_ticks

    assert tuple(controller.bits) == view.result.bits

    return CalculationResult(
        result=view.result,
        frames=tuple(view.frames),
    )


def check_frames(number, frames):
    current = number
    bits = []

    for index, frame in enumerate(
        frames,
        start=1,
    ):
        bits.append(current % 2)

        current = current // 2

        assert frame.N0 == number
        assert frame.N == current
        assert frame.idx == index

        assert frame.bits == tuple(bits)

        assert frame.tick_count == index
        assert frame.view_tick_count == 2 * index

    assert current == 0


def check_case(number, expected_binary):
    auto = run_calculation(
        number,
        CalculationMode.RUN_TO_COMPLETION,
    )

    step = run_calculation(
        number,
        CalculationMode.STEP_BY_STEP,
    )

    assert auto == step

    assert auto.binary == expected_binary

    # Независимая проверка результата.
    assert auto.binary == format(number, "b")

    assert int(auto.binary, 2) == number

    k = number.bit_length()

    assert len(auto.frames) == k

    assert auto.tick_count == k + 1
    assert auto.view_tick_count == 2 * k

    assert auto.total_ticks == 3 * k + 1

    check_frames(number, auto.frames)

    print(f"N = {number}")

    print("Bits:", auto.result.bits)
    print("Binary:", auto.binary)

    print("Frames:", len(auto.frames))

    print("Controller tick:", auto.tick_count)
    print("View tick:", auto.view_tick_count)
    print("Total tick:", auto.total_ticks)

    print("PASSED")
    print()


def check_invalid_inputs():
    for value in (-1, -6, "abc", "2.5", 2.5, True):
        try:
            validate_number(value)
        except ValueError:
            continue

        raise AssertionError(
            f"Invalid input accepted: {value}"
        )

    print("Invalid inputs: PASSED")
    print()


def main():
    check_case(6, "110")

    check_case(0, "0")
    check_case(1, "1")
    check_case(2, "10")
    check_case(8, "1000")
    check_case(13, "1101")
    check_case(255, "11111111")

    check_invalid_inputs()

    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()