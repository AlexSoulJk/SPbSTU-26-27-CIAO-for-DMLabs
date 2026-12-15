from __future__ import annotations
from dataclasses import dataclass
from ciao import Runtime, TraceEvent
from .automatos.view import View
from labs.zlodeev.pascal_triangle import Bounds, StartInput, build_sample

@dataclass(frozen=True)
class ExecutionResult:
    R: int | None
    trace: tuple[TraceEvent, ...]

def run_headless(start_input: StartInput) -> ExecutionResult:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.bounds, Bounds.start, start_input)
    runtime.run()
    for _ in range(1000):
        if runtime.snapshot(sample.bounds).state is Bounds.finish:
            break
        if runtime.snapshot(sample.view).state is not View.ready:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
    ctx = runtime.snapshot(sample.bounds).context
    return ExecutionResult(R=ctx.R, trace=runtime.trace)

def main() -> None:
    from collections import Counter

    result = run_headless(StartInput(m=5, n=2))
    print(f"Результат C(5, 2) = {result.R}")
    print(f"Всего событий в трассе: {len(result.trace)}")

    ticks = Counter()
    for event in result.trace:
        if getattr(event, "operation", None) == "tick":
            ticks[getattr(event, "object_name", "?")] += 1
    print("Такты по автоматам:", dict(ticks), "сумма:", sum(ticks.values()))

    if result.trace:
        print("Первое событие трассы (для сверки имён полей):")
        print(result.trace[0])

if __name__ == "__main__":
    main()