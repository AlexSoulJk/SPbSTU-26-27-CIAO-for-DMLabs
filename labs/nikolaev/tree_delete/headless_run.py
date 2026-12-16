
from ciao import Runtime

from .automatos import TreeDeleteView
from .contracts import CalculationMode, StartInput
from .program import build_sample


def run_delete(values: tuple[int, ...], key: int):
    sample = build_sample()
    runtime = Runtime(sample.program)

    request = StartInput(
        values=values,
        key=key,
        mode=CalculationMode.RUN_TO_COMPLETION,
    )

    runtime.send(
        sample.view,
        TreeDeleteView.init_clicked,
        request,
    )
    runtime.run(max_steps=None)

    context = runtime.snapshot(sample.view).context
    return context.history


def main():
    values = (50, 30, 70, 20, 40, 60, 80)
    key = 30

    history = run_delete(values, key)

    for number, snapshot in enumerate(history, start=1):
        print(f"\nШаг {number}: {snapshot.message}")
        print(f"Корень: {snapshot.root}")
        print(f"Фаза: {snapshot.phase}")
        for node in snapshot.nodes:
            print(
                f"  {node[0]}: "
                f"левый={node[1]}, "
                f"правый={node[2]}, "
                f"родитель={node[3]}"
            )


if __name__ == "__main__":
    main()
