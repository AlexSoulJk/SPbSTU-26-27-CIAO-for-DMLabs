from __future__ import annotations
from dataclasses import dataclass
from ciao import Runtime, TraceEvent
from labs.zlodeev.sort_tree_insert import (Controller, View, StartInput,
                                           build_sample, snapshot_tree)
from labs.zlodeev.sort_tree_insert.contracts import TreeSnapshot


@dataclass(frozen=True)
class ExecutionResult:
    tree: TreeSnapshot
    trace: tuple[TraceEvent, ...]


def run_headless(start_input: StartInput) -> ExecutionResult:
    sample = build_sample()
    runtime = Runtime(sample.program)
    runtime.send(sample.controller, Controller.start, start_input)
    runtime.run()
    for _ in range(1000):
        if runtime.snapshot(sample.controller).state is Controller.finish:
            break
        if runtime.snapshot(sample.view).state is not View.wait:
            runtime.send(sample.view, View.frame_presented)
            runtime.run()
    else:
        raise RuntimeError("Алгоритм не завершился за 1000 подтверждений кадра")
    ctx = runtime.snapshot(sample.controller).context
    return ExecutionResult(tree=snapshot_tree(ctx.T), trace=runtime.trace)


def main() -> None:
    from collections import Counter

    result = run_headless(StartInput(keys=(5, 3, 7, 2, 4), a=6))
    print(f"Итоговое дерево: {result.tree}")
    ticks = Counter(e.object_name for e in result.trace if e.operation == "tick")
    print("Такты Controller (d + 1):", ticks["c"])


if __name__ == "__main__":
    main()