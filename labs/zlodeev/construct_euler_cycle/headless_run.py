from __future__ import annotations
from dataclasses import dataclass
from ciao import Runtime, TraceEvent
from labs.zlodeev.construct_euler_cycle import (Controller, View, StartInput,
                                                build_sample)


@dataclass(frozen=True)
class ExecutionResult:
    cycle: tuple[int, ...]
    trace: tuple[TraceEvent, ...]


def run_headless(start_input: StartInput) -> ExecutionResult:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.controller, Controller.start, start_input)
    runtime.run()
    for _ in range(10000):
        if runtime.snapshot(sample.controller).state is Controller.finish:
            break
        if runtime.snapshot(sample.view).state is not View.wait:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
    else:
        raise RuntimeError("Алгоритм не завершился за 10000 подтверждений кадра")
    ctx = runtime.snapshot(sample.controller).context
    return ExecutionResult(cycle=tuple(ctx.Z[1:ctx.z + 1]), trace=runtime.trace)


def main() -> None:
    from collections import Counter

    edges = ((1, 2), (1, 5), (3, 5), (2, 3), (3, 4), (1, 3), (4, 5), (5, 6), (1, 6))
    result = run_headless(StartInput(p=6, v0=2, edges=edges))
    print(f"Эйлеров цикл: {result.cycle}")
    ticks = Counter(e.object_name for e in result.trace if e.operation == "tick")
    frames = sum(1 for e in result.trace
                 if e.object_name == "view" and e.operation == "draw")
    print(f"Такты Controller (4q+3): {ticks['ctrl']}, кадров View (q+1): {frames}")


if __name__ == "__main__":
    main()