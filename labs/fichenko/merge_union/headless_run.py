"""Headless-запуск той же программы слияния без Window и Tkinter."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ciao import Runtime, TraceEvent

from . import (
    EXAMPLE_A,
    EXAMPLE_B,
    CalculationMode,
    List,
    MergeView,
    StartInput,
    ViewContext,
    build_sample,
    parse_list,
)


@dataclass(frozen=True)
class UnionResult:
    union: List
    view: ViewContext
    trace: tuple[TraceEvent, ...]


def _format_parameters(parameters: Mapping[str, Any]) -> str:
    return ", ".join(f"{name}={value!r}" for name, value in parameters.items())


def format_operation_trace(trace: Sequence[TraceEvent]) -> str:
    """Форматирует последовательные события Runtime."""

    lines: list[str] = []
    for event in trace:
        parameters = _format_parameters(event.parameters)
        lines.append(
            f"#{event.step_number:03d} "
            f"{event.object_name}.{event.operation}({parameters})"
        )
        transition = event.transition or "без перехода"
        lines.append(
            f"    {event.source_state} --{transition}--> "
            f"{event.target_state} [{event.status.value}]"
        )
        for emitted in event.emitted:
            emitted_parameters = _format_parameters(emitted.parameters)
            lines.append(
                f"    emit -> {emitted.target}.{emitted.operation}"
                f"({emitted_parameters})"
            )
    return "\n".join(lines)


def run_union(a: List, b: List) -> UnionResult:
    """Выполняет ту же команду View, что и «Загрузить» в режиме «До конца»."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        MergeView.init_clicked,
        StartInput(a, b, CalculationMode.RUN_TO_COMPLETION),
    )
    runtime.run(max_steps=None)
    view = runtime.snapshot(sample.view).context
    return UnionResult(view.history[-1].c, view, runtime.trace)


def main() -> None:
    a, b = parse_list(EXAMPLE_A), parse_list(EXAMPLE_B)
    result = run_union(a, b)
    print(f"A = {a}, B = {b}")
    print(f"C = {result.union}")
    print(f"снимков в истории View: {len(result.view.history)}")


if __name__ == "__main__":
    main()
