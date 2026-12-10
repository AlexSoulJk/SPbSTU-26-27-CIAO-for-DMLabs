"""Headless-запуск той же программы Уоршалла без Window и Tkinter."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ciao import Runtime, TraceEvent

from . import (
    EXAMPLE_RELATION,
    CalculationMode,
    Matrix,
    StartInput,
    ViewContext,
    WarshallView,
    build_sample,
    parse_relation,
)


@dataclass(frozen=True)
class ClosureResult:
    closure: Matrix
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


def run_closure(relation: Matrix) -> ClosureResult:
    """Выполняет ту же команду View, что и кнопка «Загрузить» в режиме «До конца»."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        WarshallView.init_clicked,
        StartInput(relation, CalculationMode.RUN_TO_COMPLETION),
    )
    runtime.run(max_steps=None)
    view = runtime.snapshot(sample.view).context
    return ClosureResult(view.history[-1].matrix, view, runtime.trace)


def main() -> None:
    relation = parse_relation(EXAMPLE_RELATION)
    result = run_closure(relation)
    print(f"R = {relation}")
    print(f"T = {result.closure}")
    print(f"шагов в истории View: {len(result.view.history)}")


if __name__ == "__main__":
    main()
