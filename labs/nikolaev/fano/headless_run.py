
from ciao import Runtime

from .automatos import FanoView
from .contracts import CalculationMode, StartInput
from .program import build_sample


def run_fano(symbols: tuple[tuple[str, float], ...]):
    sample = build_sample()
    runtime = Runtime(sample.program)

    request = StartInput(
        symbols=symbols,
        mode=CalculationMode.RUN_TO_COMPLETION,
    )

    runtime.send(
        sample.view,
        FanoView.init_clicked,
        request,
    )
    runtime.run(max_steps=None)

    context = runtime.snapshot(sample.view).context
    return context.history


def main():
    symbols = (
        ("A", 0.4),
        ("B", 0.3),
        ("C", 0.2),
        ("D", 0.1),
    )

    history = run_fano(symbols)

    for number, snapshot in enumerate(history, start=1):
        print(f"\nШаг {number}: {snapshot.message}")
        print(f"Фаза: {snapshot.phase}")

        for symbol in snapshot.symbols:
            print(
                f"  {symbol[0]}: "
                f"вероятность={symbol[1]:.3f}, "
                f"код={symbol[2]}"
            )


if __name__ == "__main__":
    main()
