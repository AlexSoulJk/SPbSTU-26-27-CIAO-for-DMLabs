"""Headless-запуск той же программы вставки без Window и Tkinter."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ciao import Runtime, TraceEvent

from . import (
    CalculationMode,
    StartInput,
    Tree,
    TreeView,
    ViewContext,
    EXAMPLE_KEY,
    EXAMPLE_KEYS,
    build_sample,
    parse_key,
    parse_tree,
)


@dataclass(frozen=True)
class InsertResult:
    tree: Tree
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


def count_ticks(trace: Sequence[TraceEvent]) -> int:
    """Сколько раз Controller обработал tick (все они выполняются в состоянии while)."""

    return sum(
        1
        for event in trace
        if event.object_name == "controller"
        and str(event.operation).split(".")[-1] == "tick"
    )


def run_insert(tree: Tree, key: int) -> InsertResult:
    """Выполняет ту же команду View, что и «Загрузить» в режиме «До конца»."""

    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(
        sample.view,
        TreeView.init_clicked,
        StartInput(tree, key, CalculationMode.RUN_TO_COMPLETION),
    )
    runtime.run(max_steps=None)
    view = runtime.snapshot(sample.view).context
    return InsertResult(view.history[-1].tree, view, runtime.trace)


def main() -> None:
    tree, key = parse_tree(EXAMPLE_KEYS), parse_key(EXAMPLE_KEY)
    result = run_insert(tree, key)
    print(f"T = {tree}, a = {key}")
    print(f"T' = {result.tree}")
    print(f"снимков в истории View: {len(result.view.history)}")
    print(f"tick в состоянии while: {count_ticks(result.trace)}")


if __name__ == "__main__":
    main()
